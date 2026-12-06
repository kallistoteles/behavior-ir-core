"""Attribute leaf CPU samples inside conservative native phase windows."""

from bisect import bisect_right
from collections import Counter
from decimal import Decimal
import json
import os
from pathlib import Path
import re
import resource
import struct
import subprocess
import sys

R = Path('/data/repos/behavior-ir-core-033')
F = R/'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
W = P/'tmp/endpoint128-profile-filtered'
NATIVE = P/'target/release/candidate-endpoint079'
BINUTILS = Path('/nix/store/1r4l0ml67smnxb4abbym0mhl3m8bfzg6-binutils-2.46/bin')
PAD_NS = 1_000_000
sys.path[:0] = [str(R/'experiments/kernel037'), str(F/'inputs')]
from runner import read, guarded, allocation_check
from admission_native081 import checked_file
from run import select_allocation


def one(rows):
    results = list(rows)
    if len(results) != 1:
        raise ValueError(f'expected one matching row, got {len(results)}')
    return results[0]


def cpu_records(raw, expected_pid):
    maps, samples = [], []
    cursor = 0
    while cursor < len(raw):
        kind, misc, size = struct.unpack_from('=IHH', raw, cursor)
        if size < 8 or cursor+size > len(raw):
            raise ValueError('CPURecordBounds')
        payload = raw[cursor+8:cursor+size]
        if kind == 1:  # PERF_RECORD_MMAP
            pid, tid, address, length, offset = struct.unpack_from('=IIQQQ',payload)
            if pid == tid == expected_pid:
                name = payload[32:].split(b'\0',1)[0].decode('utf-8')
                maps.append((address,length,offset,name))
        elif kind == 9:  # PERF_RECORD_SAMPLE
            ip,pid,tid,when = struct.unpack('=QIIQ',payload)
            if pid != expected_pid or tid != expected_pid or misc & 7 != 2:
                raise ValueError('CPURecordSubject')
            samples.append((when, ip))
        elif kind not in {4,7}:  # EXIT and FORK records are metadata.
            raise ValueError(f'CPUUnexpectedRecord:{kind}')
        cursor += size
    assert samples and maps and all(a[0]<=b[0] for a,b in zip(samples,samples[1:]))
    return maps, samples


def captured_names(binary, dynamic=False):
    cmd = [str(BINUTILS/'readelf'),'-Wl',str(binary)]
    headers = subprocess.check_output(cmd,text=True,timeout=12).splitlines()
    segment = one(row.split() for row in headers
                  if row.split() and row.split()[0]=='LOAD' and 'E' in row.split()[6:-1])
    start_offset,virtual_start = (int(value,16) for value in segment[1:3])
    cmd = [str(BINUTILS/'nm'),'--defined-only','-n','-S','--demangle',str(binary)]
    if dynamic:
        cmd.insert(1,'-D')
    lines = subprocess.check_output(cmd,text=True,timeout=12).splitlines()
    functions = {}
    for line in lines:
        fields=line.split(maxsplit=3)
        if len(fields)!=4 or fields[2] not in {'T','t','W','w'}:
            continue
        address,size=int(fields[0],16),int(fields[1],16)
        functions.setdefault(address,[]).append((size,fields[3]))
    offsets = sorted(functions)
    return virtual_start-start_offset,functions,offsets


def lookup(ip, maps, symbols):
    matches=[m for m in maps if m[0]<=ip<m[0]+m[1]]
    if not matches:
        return '<unmapped user IP>'
    mapping=one(matches)
    name=Path(mapping[3]).name
    if mapping[3] not in symbols:
        return f'<{name}>'
    bias,functions,offsets=symbols[mapping[3]]
    pc=ip-mapping[0]+mapping[2]+bias
    idx=bisect_right(offsets,pc)-1
    if idx<0:
        return f'<{name}: before first symbol>'
    address=offsets[idx]
    names={name for size,name in functions[address] if pc<address+size}
    if not names:
        return f'<{name}: unresolved leaf>'
    # Preserve aliases for a symbol address instead of arbitrarily attributing it.
    return ' / '.join(sorted(names))


def ns(value):
    return int(Decimal(value)*10**9)


def parse_trace(raw):
    result=[]
    for line in raw.decode().splitlines():
        match = re.match(r'^([0-9]+)\s+([0-9]+\.[0-9]+) (.*)$',line)
        assert match is not None
        result.append((int(match[1]), ns(match[2]), match[3]))
    return result


def fsync_on(calls, path, pid=None):
    target=re.compile(r'^fsync\([0-9]+<'+re.escape(str(path))+r'>\) = 0 <([0-9.]+)>$')
    return [(actor,when,when+ns(m[1])) for actor,when,body in calls
            if (pid is None or actor==pid) and (m := target.fullmatch(body))]


def phase_windows(calls, pid, product, sample):
    i=sample['index']
    reference=product/'observations'/f'reference-{i:04d}.json.gz'
    response=product/'responses'/f'response-{i:04d}.json'
    journal=product/'journal'/f'journal-{sample["position"]:020d}.json'
    gzip_pid,_,_=one(fsync_on(calls,reference))
    waited=one(when for actor,when,body in calls if actor==pid and 'wait4 resumed' in body
               and re.search(r' = '+str(gzip_pid)+r' <[0-9.]+>$',body))
    _,response_start,response_end=one(fsync_on(calls,response,pid))
    _,audit_start,_=one(fsync_on(calls,journal,pid))
    _,_,response_dir_end=one(row for row in fsync_on(calls,response.parent,pid)
                             if response_end <= row[1] < audit_start)
    complete=sample['complete_ns']
    stages=('decode_ns','prepare_ns','commit_with_recovery_ns','delivery_ns')
    slack=complete-sum(sample[key] for key in stages)
    assert 0<=slack<=500_000
    pre_delivery=sum(sample[key] for key in stages[:-1])
    earliest=max(waited,response_dir_end-complete)-PAD_NS
    latest=min(audit_start-complete,response_start-pre_delivery)+PAD_NS
    assert earliest<=latest and latest-earliest<12_000_000
    windows={}
    offset=0
    for stage in stages:
        start=latest+offset+slack
        offset+=sample[stage]
        end=earliest+offset
        if start<end:
            windows[stage]=dict(start_ns=start,end_ns=end)
    return dict(start_lower_ns=earliest,start_upper_ns=latest,
                unallocated_endpoint_timer_ns=slack,windows=windows)


def verify_controls(raw,pid,calls,sample):
    altered=bytearray(raw)
    offset=0
    while struct.unpack_from('=I',altered,offset)[0]!=9:
        offset+=struct.unpack_from('=H',altered,offset+6)[0]
    struct.pack_into('=I',altered,offset+16,pid+1)
    results={}
    try:
        cpu_records(altered,pid)
    except ValueError as exc:
        assert str(exc)=='CPURecordSubject'
        results['foreign_cpu_sample']=str(exc)
    else:
        raise ValueError('CPUControlAccepted')
    response=W/'products/responses'/f'response-{sample["index"]:04d}.json'
    reduced=[row for row in calls if f'<{response}>' not in row[2]]
    assert len(reduced)==len(calls)-1
    try:
        phase_windows(reduced,pid,W/'products',sample)
    except ValueError as exc:
        assert str(exc)=='expected one matching row, got 0'
        results['missing_response_anchor']=str(exc)
    else:
        raise ValueError('PhaseControlAccepted')
    return results


def report():
    result=json.loads(read(W/'result.json'))
    assert result['source_unchanged'] and result['recovery']['no_append'] and result['recovery']['exact_original_response']
    assert all(c['exit_code']==0 and c['group_empty'] and c['stop_reason'] is None for c in result['commands'].values())
    assert result['binary']==checked_file(NATIVE,32*1024**2)
    assert all(checked_file(Path(ref['path']),512*1024)==ref for ref in result['profile_artifacts'])
    worker=result['perf_worker']
    assert worker['child_finished'] and worker['clock']=='CLOCK_REALTIME'
    samples_raw=read(W/'cpu-records.raw')
    maps,samples=cpu_records(samples_raw,worker['pid'])
    assert len(samples_raw)==worker['byte_count'] and worker['period_ns']==1_000_000
    assert len([m for m in maps if m[3]==str(NATIVE)])==1
    calls=parse_trace(read(W/'syscalls.txt'))
    tools=[checked_file(BINUTILS/k,16*1024**2) for k in ('readelf','nm')]
    libc=Path(one(m[3] for m in maps if Path(m[3]).name=='libc.so.6'))
    assert libc.is_relative_to(Path('/nix/store')) and libc.parent.name=='lib'
    libc_ref=checked_file(libc,16*1024**2)
    symbols={str(NATIVE):captured_names(NATIVE),str(libc):captured_names(libc,dynamic=True)}
    cells=[]
    for sample in result['workload']['samples']:
        support=phase_windows(calls,worker['pid'],W/'products',sample)
        phases={}
        for stage,interval in support['windows'].items():
            counts=Counter(lookup(ip,maps,symbols) for when,ip in samples
                           if interval['start_ns'] <= when < interval['end_ns'])
            phases[stage]=dict(samples=sum(counts.values()),leaf_counts=counts.most_common())
        cells.append(dict(index=sample['index'],action=sample['action'],time_support=support,phase_sample_counts=phases))
    assert all(checked_file(Path(tool['path']),16*1024**2)==tool for tool in tools)
    assert checked_file(NATIVE,32*1024**2)==result['binary']
    assert checked_file(libc,16*1024**2)==libc_ref
    controls=verify_controls(samples_raw,worker['pid'],calls,result['workload']['samples'][0])
    return dict(cells=cells,whole_process_user_samples=len(samples),binary=result['binary'],
                trace_result=checked_file(W/'result.json',512*1024),binutils=tools,libc=libc_ref,controls=controls,period_ns=worker['period_ns'],
                boundary_pad_ns=PAD_NS,scope='Leaf samples in clock-aligned phase interiors; timer windows are conditional on no realtime step. Trace/sampling and host overhead remain. Counts are diagnostic, not phase CPU duration or a counterfactual speedup.',
                whole_product_complete=False)


if __name__ == '__main__':
    allocation_check(select_allocation(F,'phase83'))
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU,(30,30))
    resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,)*2)
    print(json.dumps(report(),indent=2))
