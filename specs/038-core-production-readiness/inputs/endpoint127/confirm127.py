"""Replay the frozen complete native Core endpoint and classify the latency miss."""
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time
import hashlib
from math import ceil

HERE = Path(__file__).absolute().parent
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
R = Path('/data/repos/behavior-ir-core-033')
F = R / 'specs/038-core-production-readiness'
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from admission_native081 import checked_file, checked_tool
from guarded_storage079 import footprints, observe, admit
from retention_io068 import sync_retained
from runner import GateRunner37, allocation_check, guarded, read
from run import select_profile, select_allocation
from phase_profile_logic import require_closed
from trace_support127 import parse_io_trace
from partition127 import partition, negative_controls
from source_manifest import verify

if P.name != 'w039' or guarded(P / 'active-tree.json').exists():
    raise ValueError('LiveNativeTree')
os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3,) * 2)
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
resource.setrlimit(resource.RLIMIT_CPU, (150, 150))
allocation = select_allocation(F, 'phase82')
allocation_check(allocation)
profile, profile_sha = select_profile(F, 'core-work10g75-root6g-data3792-active')
g = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
usage, free = observe(g)
MIB = 1024**2
growth = dict(cache_growth=0, temporary_growth=4*MIB, evidence_growth=128*1024,
              data_growth=128*1024)
admit(g.limits, usage, free, **growth)

mode=sys.argv[1]
assert mode in {'baseline','trace'}
assert mode=='trace'
w=guarded(P/'tmp/endpoint127-trace-confirmed')
w.mkdir(mode=0o700)
root=w/'products'
published=P/'endpoint-projects/candidate079'
build_path=published/'build-result.json'
subject_path=published/'subject.json'
built=json.loads(read(build_path))
subject=json.loads(read(subject_path))
binary=P/'target/release/candidate-endpoint079'
binary_ref=checked_file(binary,32*MIB)
assert binary_ref['sha256']==built['binary_sha256']=='a465f96f42018ec66a11dadb4cb159aa5126546eae99127394304b7aae5aa99d'
assert binary_ref['bytes']==built['binary_bytes']
assert hashlib.sha256(read(subject_path)).hexdigest()==built['subject_sha256']
quality=json.loads(read(F/'evidence/current-native-quality-022.json'))
manifest=quality['files_manifest']
assert manifest==subject['native_source_manifest'] and manifest['sha256']=='954a9ad44d75c3180537fd21bbaf87e19d288bbb124211099f50da94affaa1ec'
receipts=[F/'evidence/candidate079-endpoint-build001/receipt.json',
          F/'evidence/candidate079-endpoint-build001-source-after.json']
require_closed(*(json.loads(read(path)) for path in receipts),{0})
models=subject['unchanged_external_model_sources']
def sources():
    assert len(verify(R,F/'evidence',manifest))==1631
    assert len(models)==120
    for ref in models:
        rel=Path(ref['path'])
        assert not rel.is_absolute() and '..' not in rel.parts
        actual=checked_file(R/rel,16*MIB)
        assert all(actual[key]==ref[key] for key in ('sha256','bytes'))
    assert checked_file(binary,32*MIB)==binary_ref
sources()
env={**os.environ,'TMPDIR':str(w),'PYTHONDONTWRITEBYTECODE':'1'}
record=dict(format='core038.complete-endpoint127.v1',prospective=dict(usage=usage,free=free,growth=growth),
            profile_sha256=profile_sha, mode=mode,binary=binary_ref,native=manifest,
            build=checked_file(build_path,MIB), build_subject=checked_file(subject_path,MIB),
            historical_build_closure=[checked_file(path,MIB) for path in receipts],commands={},
            controller=checked_file(Path(__file__),MIB),whole_product_complete=False)
packet = []
runtime_cap=3500*1024
peak = 0

def check_live():
    global peak
    allocation_check(allocation)
    peak = max(peak,footprints({'local':w})['local'])
    if peak >= runtime_cap:
        raise ValueError('LocalTemporaryCap')
    for base,key in ((P,'root_stop_bytes'),(R,'data_stop_bytes')):
        fs=os.statvfs(base)
        if fs.f_bavail*fs.f_frsize < g.limits[key]:
            raise ValueError('PhysicalFreeFloor')

def limits():
    resource.setrlimit(resource.RLIMIT_FSIZE,(8*MIB,)*2)
    resource.setrlimit(resource.RLIMIT_CPU,(80,80))

def run(label,argv):
    print(label,'start',flush=True)
    out=w/(label+'.stdout'); err=w/(label+'.stderr')
    stop=None
    with out.open('xb') as stdout, err.open('xb') as stderr:
        proc=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,
                              cwd=w,env=env,preexec_fn=limits,start_new_session=True)
        started=time.monotonic()
        while proc.poll() is None:
            try:
                check_live()
                if time.monotonic()-started>100:
                    raise ValueError('Deadline')
            except BaseException as exc:
                stop=f'{type(exc).__name__}:{exc}'
                os.killpg(proc.pid,signal.SIGKILL)
                break
            time.sleep(0.10)
        code=proc.wait(timeout=5)
    try:
        os.killpg(proc.pid,0)
    except ProcessLookupError:
        closed=True
    else:
        os.killpg(proc.pid,signal.SIGKILL)
        closed=False
    record['commands'][label]=dict(argv=argv,exit_code=code,stop_reason=stop,group_empty=closed,
        elapsed_seconds=time.monotonic()-started,stdout=checked_file(out,8*MIB),stderr=checked_file(err,8*MIB))
    packet.extend([out,err])
    print(label,code,'peak',peak,'stop',stop,flush=True)
    if code or stop:
        print(err.read_bytes()[-4200:].decode(errors='replace'),flush=True)
    assert closed and stop is None
    check_live()
    return code

def load_file(path):
    return json.loads(read(path))

try:
    args=[str(binary),'run',str(root),'256','8','0','2']
    trace=w/'syscalls.txt'
    if mode=='trace':
        tracer=Path('/run/current-system/sw/bin/strace').resolve(strict=True)
        record['tracer']=checked_file(tracer,16*MIB)
        previous=P/'tmp/endpoint127-baseline'
        ref=load_file(previous/'result.json')
        assert ref['source_unchanged'] and ref['diagnostic_target_met'] is False
        assert ref['binary']==binary_ref and ref['commands']['run']['exit_code']==0
        args=[str(tracer),'-f','--always-show-pid','-qq','-ttt','-T','-y','-s','4096','-e',
              'trace=fsync,fdatasync,rename,renameat,renameat2','-o',str(trace),*args]
    assert run('run',args)==0
    workload=load_file(root/'result.json')
    assert workload['format']=='core038.complete-endpoint.v1'
    assert all(workload[k]==v for k,v in dict(population=256,initial_history=8,warmup=0,sample_count=2,
                                              full_original_eight_observations=True).items())
    assert workload['debug_assertions'] is False and workload['whole_product_complete'] is False
    samples=workload['samples']
    durations=sorted(row['complete_ns'] for row in samples)
    assert len(durations)==2 and all(type(t) is int and t>0 for t in durations)
    assert workload['p50_ns']==durations[ceil(.50*len(samples))-1]
    assert workload['p95_ns']==durations[ceil(.95*len(samples))-1]
    assert all(row['exact_reply_history_record_support'] is True and row['affected_entities']==1
               and row['file_syncs']==row['directory_syncs']==1 for row in samples)
    assert run('restart',[str(binary),'restart',str(root)])==0
    restart=load_file(root/'restart-result.json')
    assert restart['no_append'] is True and restart['exact_original_response'] is True
    assert restart['history']==workload['final_history']
    record['diagnostic_target_met']=(workload['p50_ns']<=50_000_000 and workload['p95_ns']<=100_000_000)
    record['workload']=workload
    record['recovery']=restart
    exact=[]
    for base in (root,root/'journal',root/'responses',root/'observations'):
        for entry in sorted(base.iterdir()):
            assert entry.name not in {'parameters.bin','compression_prover_key.bin'}
            if entry in [root/'journal',root/'responses',root/'observations']:
                continue
            assert entry.suffix in {'.json','.gz','.lock'} and not entry.is_symlink()
            if entry.name not in {'result.json','restart-result.json'}:
                ref=checked_file(entry,8*MIB)
                del ref['path']
                exact.append(dict(name=str(entry.relative_to(root)),**ref))
            packet.append(entry)
    record['non_timing_products']=sorted(exact,key=lambda x:x['name'])
    if mode=='trace':
        assert record['non_timing_products']==load_file(previous/'result.json')['non_timing_products']
        rows,renames,groups=parse_io_trace(read(trace).decode(),root,8)
        record['trace_partition']=partition(rows,root,samples,8)
        record['trace_partition_controls']=negative_controls(rows,root,samples,8)
        record['partition_source']=checked_file(HERE/'partition127.py',MIB)
        record['trace_parser']=checked_file(HERE/'trace_support127.py',MIB)
        record['trace_raw']=checked_file(trace,2*MIB)
        record['trace_groups']=groups
        record['trace_syncs']=rows
        record['trace_renames']=renames
        packet.append(trace)
    print(json.dumps({key:workload[key] for key in ('p50_ns','p95_ns','sample_count')}),flush=True)
    print('diagnostic target', 'met' if record['diagnostic_target_met'] else 'missed',flush=True)
finally:
    sources()
    assert checked_file(Path(__file__),MIB)==record['controller']
    if 'trace_parser' in record:
        assert checked_file(HERE/'trace_support127.py',MIB)==record['trace_parser']
        assert checked_file(HERE/'partition127.py',MIB)==record['partition_source']
    record['source_unchanged']=True
    record['local_peak_bytes']=peak
    result=w/'result.json'
    result.write_text(json.dumps(record,indent=2)+'\n')
    sync_retained([*packet,result],{w,w.parent,*(path.parent for path in packet)})
