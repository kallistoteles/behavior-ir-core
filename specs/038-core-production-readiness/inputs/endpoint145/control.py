"""Repeat the small frozen cell with the earlier and current release endpoints under the same ext4 scope."""
import gzip
import json
from math import ceil
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import tarfile
import time

R=Path('/data/repos/behavior-ir-core-033')
F=R/'specs/038-core-production-readiness'
E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs'),str(F/'inputs/replay135'),
              '/dev/shm/core038-replay144-inputs']
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import footprints,observe,admit
from admission_native081 import checked_file
from source_manifest import verify
import matrix135 as reference
import retain

MIB=1024**2
loc=Path(__file__).absolute().parent
config_path=loc/'profile.json'
scope=json.loads(read(config_path))
assert not guarded(P/'active-tree.json').exists()
allocation=select_allocation(F,scope['allocation'])
prof, ph=select_profile(F,scope['base_profile'])
assert ph==scope['preserved_base_sha256']
g=GateRunner37(profile_path=prof,expected_sha=ph,allocation_path=allocation)
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
for kind,bound in [(resource.RLIMIT_AS,scope['address_space_bytes']),
                   (resource.RLIMIT_CPU,scope['bounded_children']['endpoint_process_cpu_seconds']),
                   (resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,16*MIB)]:
    resource.setrlimit(kind,(bound,bound))
bound={**g.limits,'root_admission_bytes':scope['root_free_floor_bytes'],
       'root_stop_bytes':scope['root_free_floor_bytes'],
       'temporary_bytes':g.limits['temporary_bytes']+scope['temporary_increase_bytes']}
subject=Path('/dev/shm/core038-endpoint145-build')
subject_receipt=checked_file(subject/'result.json',MIB)
build=json.loads(read(subject/'result.json'))
assert build['status']=='passed'
assert all(x['group_empty'] and x['stop_reason'] is None and x['exit_code']==0 for x in build['commands'].values())
assert checked_file(config_path,MIB)==build['diagnostic_profile']
binary=build['artifacts']['candidate_endpoint079']
assert checked_file(Path(binary['path']),32*MIB)==binary
assert all(checked_file(Path(x['path']),32*MIB)==x for x in build['artifacts'].values())
native=verify(R,E,build['source_manifest'])
assert len(native)==1631
work=guarded(Path('/dev/shm/core038-endpoint145-control'))
output=guarded(P/'tmp/endpoint145-control-products')
ram=retain.active_ram()
for name in ('core038-replay144','core038-replay144-retry','core038-replay144-probe',
             'core038-endpoint145-inputs','core038-endpoint145-build','core038-endpoint145-matrix'):
    ram[name]=Path('/dev/shm')/name
assert all(path.exists() for path in ram.values())
usage,free=observe(g)
charged={**usage,'temporary':usage['temporary']+sum(footprints(ram).values())}
admit(bound,charged,free,temporary_growth=24*MIB,evidence_growth=scope['new_data_bytes'],
      data_growth=scope['new_data_bytes'])
work.mkdir(mode=0o700)
output.mkdir(mode=0o700)
assert output.stat().st_dev==P.stat().st_dev and output.stat().st_dev!=R.stat().st_dev
reference.W=work
host=reference.hardware()
config=json.loads(read(F/'inputs/performance079.json'))
assert host['measurement_filesystem']['type']=='ext4'
for name in ('kernel','machine','cpu_model'):
    assert host[name]==config['hardware'][name]
for name in ('source','type','mount'):
    assert host['measurement_filesystem'][name]==config['hardware']['measurement_filesystem'][name]
assert build['source_manifest']==config['native_source_manifest']
manifest,archive=reference.baseline()
cell,=(x for x in config['cells'] if x['id']=='n2-h8')
cases=[dict(cell,slot='prior'),dict(cell,slot='current')]
first_pass=Path('/dev/shm/core038-endpoint145-matrix/result.json')
matrix=json.loads(read(first_pass))
assert matrix['status']=='passed_diagnostic' and matrix['binary']==binary
matrix_receipt=checked_file(first_pass,MIB)
archived=P/'tmp/custody-journal134-release-fault/result.json'
custody=json.loads(read(archived))
assert custody['exact_payloads_verified']
archived_root=guarded(Path(custody['archive']['path']))
assert archived_root.parent==archived.parent and checked_file(archived_root,26*MIB)==custody['archive']
earlier_receipt=E/'recovery133/result.json'
assert checked_file(earlier_receipt,MIB)==custody['receipts']['133']
earlier=json.loads(read(earlier_receipt))['built_artifacts']['candidate_endpoint079']
member='133/candidate_endpoint079'
assert custody['members'][member]['ref']==earlier
restored=work/'earlier-endpoint'
with tarfile.open(archived_root,'r:xz') as pack:
    entry=pack.getmember(member)
    assert entry.isfile() and entry.size==earlier['bytes']<32*MIB
    stream=pack.extractfile(entry)
    assert stream is not None
    with restored.open('xb') as f:
        f.write(stream.read(entry.size+1))
        os.fchmod(f.fileno(),0o700)
        f.flush()
        os.fsync(f.fileno())
control=checked_file(restored,32*MIB)
assert all(control[k]==earlier[k] for k in ('sha256','bytes'))
typed=json.loads(read(Path('/dev/shm/core038-transition139-handoff-retry/result.json')))
bwrap=typed['bwrap']
assert checked_file(Path(bwrap['path']),2*MIB)==bwrap
alias=str(output)
sandbox=[bwrap['path'],'--unshare-all','--die-with-parent','--new-session','--clearenv','--dev','/dev','--proc','/proc',
         '--ro-bind','/nix/store','/nix/store','--ro-bind',str(subject),str(subject),
         '--ro-bind',str(restored),str(restored),
         '--bind',str(output),alias,'--chdir',alias,'--setenv','TMPDIR',alias,'--setenv','TZ','UTC',
         '--setenv','CORE141_PATH','handoff']
receipt=dict(format='core038.endpoint145-ext4-small-control.v1',profile_sha256=ph,
             diagnostic_profile=checked_file(config_path,MIB),allocation=checked_file(allocation,MIB),
             workload=checked_file(F/'inputs/performance079.json',MIB),hardware=host,affinity=sorted(os.sched_getaffinity(0)),
             controller=checked_file(Path(__file__),MIB),compile=subject_receipt,binary=binary,archive=archive,
             earlier_control=control,earlier_binary_custody=checked_file(archived,MIB),original_matrix=matrix_receipt,
             canonical_resources=False,whole_product_complete=False,cells=[],commands={})
reference.persist(work/'prospective.json',receipt)
print('frozen ext4 diagnostic admitted',free,charged['temporary'],flush=True)

def get_direct(leader,executable):
    visited=set()
    todo=[leader]
    result={}
    while todo:
        pid=todo.pop()
        assert pid!=2217256 and pid not in visited and len(visited)<32
        visited.add(pid)
        try:
            path=Path(f'/proc/{pid}')
            first=(path/'cmdline').read_bytes().split(b'\0',1)[0]
            if first==os.fsencode(executable):
                result=reference.child_sample(pid)
                break
            todo.extend(int(x) for x in (path/'task'/str(pid)/'children').read_text().split())
        except (FileNotFoundError,ProcessLookupError):
            pass
    return result

def watch():
    allocation_check(allocation)
    for path, floor in ((P,bound['root_stop_bytes']),(R,bound['data_stop_bytes']),(work,64*MIB)):
        info=os.statvfs(path)
        if info.f_bavail*info.f_frsize<floor:
            raise ValueError('PhysicalFreeFloor')
    line=next(x for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:'))
    if int(line.split()[1])*1024<bound['host_available_stop_bytes']:
        raise ValueError('HostMemoryFloor')

def run(label,args,folder,cap):
    cmd=[*sandbox,'--',*args]
    stdout,stderr=work/(label+'.stdout'),work/(label+'.stderr')
    start=time.monotonic()
    stop=None
    peak=0
    direct={}
    self_start=resource.getrusage(resource.RUSAGE_SELF)
    child_start=resource.getrusage(resource.RUSAGE_CHILDREN)
    with stdout.open('xb') as out,stderr.open('xb') as err:
        proc=subprocess.Popen(cmd,stdout=out,stderr=err,stdin=subprocess.DEVNULL,start_new_session=True)
        while proc.poll() is None:
            try:
                watch()
                for key,value in get_direct(proc.pid,args[0]).items():
                    direct[key]=max(direct.get(key,0),value)
                if folder.exists():
                    peak=max(peak,reference.footprint(folder))
                if peak>cap:
                    raise ValueError(f'CellStorageStop:{peak}')
                if time.monotonic()-start>scope['worker_deadline_seconds']:
                    raise ValueError('CellDeadline')
            except BaseException as ex:
                stop=f'{type(ex).__name__}:{ex}'
                try:
                    os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
                break
            time.sleep(.65)
        code=proc.wait(timeout=10)
    try:
        os.killpg(proc.pid,0)
    except ProcessLookupError:
        closed=True
    else:
        os.killpg(proc.pid,signal.SIGKILL)
        closed=False
    record=dict(argv=cmd,exit_code=code,group_empty=closed,stop_reason=stop,elapsed_seconds=time.monotonic()-start,
        sampled_direct_process=direct,peak_output_bytes=peak,
        observer_cpu=reference.resource_delta(self_start,resource.getrusage(resource.RUSAGE_SELF)),
        waited_children=reference.resource_delta(child_start,resource.getrusage(resource.RUSAGE_CHILDREN)),
        stdout=checked_file(stdout,MIB),stderr=checked_file(stderr,MIB))
    receipt['commands'][label]=record
    reference.persist(work/(label+'.json'),record)
    print(label,code,stop,peak,flush=True)
    if stop or code:
        print(read(stderr)[-4700:].decode(errors='replace'),flush=True)
    assert code==0 and closed and stop is None
    watch()
    return record

status='incomplete'
try:
    for cell in cases:
        tag=cell['id']+'-'+cell['slot']
        selected=control if cell['slot']=='prior' else binary
        folder=guarded(output/tag)
        assert not folder.exists()
        expected=reference.products(manifest,cell['id'])
        size=sum(row['original_bytes'] for row in expected.values())
        projected=size+9*MIB
        assert projected<=scope['max_cell_temporary_growth_bytes']
        usage,free=observe(g)
        temp=sum(footprints({**ram,'matrix-evidence':work}).values())
        admit(bound,{**usage,'temporary':usage['temporary']+temp},free,temporary_growth=projected,
              evidence_growth=scope['new_data_bytes'],data_growth=scope['new_data_bytes'])
        cap=size+5*MIB
        receipt.setdefault('cell_admission',{})[tag]=dict(estimated=projected,branch_limit=cap,
                                                        current=usage,charged_tmpfs=temp,free=free)
        endpoint=run(tag+'-run',[selected['path'],'run',str(folder),*(str(cell[key])
                     for key in ('population','history','warmup','samples'))],folder,cap)
        restart=run(tag+'-restart',[selected['path'],'restart',str(folder)],folder,cap)
        expected_count=cell['history']+cell['warmup']+cell['samples']
        stdout=read(Path(endpoint['stdout']['path']))
        if cell['slot']=='current':
            assert f'forwarded_transition_count={expected_count}'.encode() in stdout
        else:
            assert b'forwarded_transition_count' not in stdout
        observed=json.loads(read(folder/'result.json'))
        recovered=json.loads(read(folder/'restart-result.json'))
        assert observed['full_original_eight_observations'] and not observed['whole_product_complete']
        assert recovered['exact_original_response'] and recovered['no_append']
        assert recovered['history']==observed['final_history']
        assert observed['samples']==observed['all_samples'][cell['warmup']:]
        samples=observed['samples']
        assert len(samples)==128 and len(observed['all_samples'])==136
        def q(key,p):
            return sorted(x[key] for x in samples)[ceil(len(samples)*p/100)-1]
        assert q('complete_ns',50)==observed['p50_ns'] and q('complete_ns',95)==observed['p95_ns']
        assert all(x['exact_reply_history_record_support'] and x['file_syncs']==x['directory_syncs']==1
                   and x['product_plus_audit_ns']==x['complete_ns']+x['audit_ns'] for x in observed['all_samples'])
        assert checked_file(Path(binary['path']),32*MIB)==binary
        exact=reference.compare_payloads(folder,manifest,expected)
        assert verify(R,E,build['source_manifest'])==native
        retained=reference.retain_equivalent_and_retire(folder,archive,manifest,expected,exact,tag)
        receipt['cells'].append(dict(case=tag,configuration=cell,endpoint=endpoint,restart=restart,
             raw_timing=checked_file(folder/'result.json',MIB),raw_restart=checked_file(folder/'restart-result.json',MIB),
             exact_files=len(exact),exact_bytes=size,originals=retained,forwarded=expected_count if cell['slot']=='current' else None,
             p50_ns=q('complete_ns',50),p95_ns=q('complete_ns',95),audit_p95_ns=q('product_plus_audit_ns',95),
             phase_medians_ns={key:q(key,50) for key in ('decode_ns','prepare_ns','commit_with_recovery_ns','delivery_ns')},
             no_append=True))
        reference.persist(work/(tag+'-qualified.json'),receipt['cells'][-1])
        print(tag,receipt['cells'][-1]['p50_ns'],receipt['cells'][-1]['p95_ns'],len(exact),flush=True)
    assert sum(c['exact_files'] for c in receipt['cells'])==1384
    status='passed_diagnostic'
finally:
    assert verify(R,E,build['source_manifest'])==native
    assert checked_file(subject/'result.json',MIB)==subject_receipt
    assert checked_file(Path(binary['path']),32*MIB)==binary
    assert checked_file(first_pass,MIB)==matrix_receipt and checked_file(restored,32*MIB)==control
    receipt.update(status=status,external_archive_unchanged=checked_file(Path(archive['path']),4*MIB)==archive)
    reference.persist(work/'result.json',receipt)
    print(status,work/'result.json',flush=True)
