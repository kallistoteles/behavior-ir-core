"""Measure strict text decode versus the existing borrowed checked-value primitive."""
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time
import hashlib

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

if P.name != 'w039' or guarded(P / 'active-tree.json').exists():
    raise ValueError('LiveNativeTree')
os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3,) * 2)
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
resource.setrlimit(resource.RLIMIT_CPU, (150, 150))
allocation = select_allocation(F, 'phase83')
allocation_check(allocation)
profile, profile_sha = select_profile(F, 'core-work10g75-root6g-data3792-active')
g = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
usage, free = observe(g)
MIB = 1024**2
growth = dict(cache_growth=0, temporary_growth=1536*1024, evidence_growth=128*1024,
              data_growth=128*1024)
admit(g.limits, usage, free, **growth)

w=guarded(P/'tmp/endpoint128-borrow')
w.mkdir(mode=0o700)
env={**os.environ,'TMPDIR':str(w),'PYTHONDONTWRITEBYTECODE':'1'}
record=dict(format='core038.borrowed-json128.v1',prospective=dict(usage=usage,free=free,growth=growth),
            controller=checked_file(Path(__file__),MIB),commands={},whole_product_complete=False)
packet = []
runtime_cap=1400*1024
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
    resource.setrlimit(resource.RLIMIT_FSIZE,(MIB,)*2)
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

production=R/'crates/behavior-core/src/canonical.rs'
source=w/'canonical.rs'
harness=w/'borrow128.rs'
profile_result=json.loads(read(P/'tmp/endpoint128-profile-filtered/result.json'))
manifest=profile_result['native']
manifest_data=read(F/'evidence'/manifest['path'])
assert hashlib.sha256(manifest_data).hexdigest()==manifest['sha256']
source_ref=next(ref for ref in json.loads(manifest_data) if ref['path']=='crates/behavior-core/src/canonical.rs')
record['canonical']=checked_file(production,MIB)
assert all(source_ref[k]==record['canonical'][k] for k in ('bytes','sha256'))
source.write_bytes(read(production))
harness.write_bytes(read(HERE/'borrow128.rs'))
record['harness']=checked_file(harness,MIB)
record['harness_input']=checked_file(HERE/'borrow128.rs',MIB)
assert record['harness']['sha256']==record['harness_input']['sha256']
packet.extend([source,harness])

fixture=[]
for index in range(2):
    name=f'responses/response-{index:04d}.json'
    ref=next(r for r in profile_result['non_timing_products'] if r['name']==name)
    path=P/'tmp/endpoint128-profile-filtered/products'/name
    measured=checked_file(path,MIB)
    assert all(measured[k]==ref[k] for k in ('bytes','sha256'))
    fixture.append(measured)
record['fixture']=fixture
original_build=P/'endpoint-projects/candidate079/build001.stderr.txt'
argv_line=next(line for line in read(original_build).decode().splitlines() if '--crate-name candidate_endpoint079 ' in line)
import re
deps=dict(re.findall(r'--extern (serde|serde_json|sha2)=(\S+\.rlib)',argv_line))
assert set(deps)=={'serde','serde_json','sha2'}
deps['thiserror']=str(P/'target/release/deps/libthiserror-95163b2631cd35c7.rlib')
record['dependencies']={tag:checked_file(Path(path),16*MIB) for tag,path in deps.items()}
record['historical_build_log']=checked_file(original_build,8*MIB)
tools=json.loads(read(F/'inputs/tools.json'))['native']
record['rustc']=checked_tool(tools['rustc'])
record['cc']=checked_tool(tools['cc'])
exe=w/'borrow128'
try:
    args=[tools['rustc']['path'],'--edition=2024','-Copt-level=3','-Coverflow-checks=yes',
          '-Cdebug-assertions=no','-Ccodegen-units=1','-Cstrip=symbols',
          '-Clinker='+tools['cc']['path'],'-Ldependency='+str(P/'target/release/deps')]
    for name,path in deps.items():
        args.extend(('--extern',f'{name}={path}'))
    assert run('build',[*args,str(harness),'-o',str(exe)])==0
    record['binary']=checked_file(exe,MIB)
    packet.append(exe)
    assert run('measure',[str(exe),*(ref['path'] for ref in fixture)])==0
    record['measurements']=[json.loads(line) for line in read(w/'measure.stdout').splitlines()]
    assert len(record['measurements'])==3
    assert all(row['exact_value'] for row in record['measurements'][:2])
    assert record['measurements'][2]['edge_controls']==5
    print(json.dumps(record['measurements']),flush=True)
finally:
    assert checked_file(production,MIB)==record['canonical']
    assert read(source)==read(production)
    assert read(harness)==read(HERE/'borrow128.rs')
    assert all(checked_file(Path(ref['path']),MIB)==ref for ref in fixture)
    assert all(checked_file(Path(ref['path']),16*MIB)==ref for ref in record['dependencies'].values())
    assert checked_file(Path(__file__),MIB)==record['controller']
    record['source_unchanged']=True
    record['local_peak_bytes']=peak
    result=w/'result.json'
    result.write_text(json.dumps(record,indent=2)+'\n')
    sync_retained([*packet,result],{w,w.parent,*(path.parent for path in packet)})
