"""Build and compare a candidate that reuses the governance content identity."""
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time
import hashlib
import re

HERE = Path(__file__).absolute().parent
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
R = Path('/data/repos/behavior-ir-core-033')
F = R / 'specs/038-core-production-readiness'
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from admission_native081 import checked_file, checked_tool
from guarded_storage079 import footprints, observe, admit
from retention_io068 import sync_retained
from source_manifest import verify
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
growth = dict(cache_growth=0, temporary_growth=8*MIB, evidence_growth=128*1024,
              data_growth=128*1024)
admit(g.limits, usage, free, **growth)

w=guarded(P/'tmp/candidate129-probe-checked')
w.mkdir(mode=0o700)
env={**os.environ,'TMPDIR':str(w),'PYTHONDONTWRITEBYTECODE':'1'}
record=dict(format='core038.candidate-identity129.v1',prospective=dict(usage=usage,free=free,growth=growth),
            controller=checked_file(Path(__file__),MIB),commands={},whole_product_complete=False)
packet = []
runtime_cap=7*MIB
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
    resource.setrlimit(resource.RLIMIT_FSIZE,(24*MIB,)*2)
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

initial=P/'tmp/candidate129-verify'
ref_path=initial/'result.json'
prior=json.loads(read(ref_path))
assert prior['source_unchanged'] and not prior['whole_product_complete']
for key,code in [('build-library',0),('build-probe',1)]:
    result=prior['commands'][key]
    assert result['exit_code']==code and result['group_empty'] and result['stop_reason'] is None
record['initial_receipt']=checked_file(ref_path,1*MIB)
lib=Path(prior['candidate_library']['path'])
assert checked_file(lib,24*MIB)==prior['candidate_library']
record['candidate_library']=prior['candidate_library']
manifest=prior['native_source_manifest']
sources=verify(R,F/'evidence',manifest)
assert len(sources)==1631
assert all(checked_file(Path(ref['path']),4*MIB)==ref for ref in prior['staged'].values())
record['native_source_manifest']=manifest
src=HERE/'candidate129_retry.rs'
local=w/'candidate129.rs'
local.write_bytes(read(src))
record['harness']=checked_file(src,MIB)
ref_source=F/'inputs/candidate_probe079.rs'
ref_body=read(ref_source)
suffix=b'\npub(super) fn content() -> [Value; 2] {\n    [action()["content"].clone(), migration()["content"].clone()]\n}\n'
fixture_copy=w/ref_source.name
fixture_copy.write_bytes(ref_body+suffix)
assert read(fixture_copy)[:-len(suffix)]==ref_body
record['preexisting_fixture']=checked_file(ref_source,MIB)
record['fixture_with_accessor']=checked_file(fixture_copy,MIB)
packet.extend([local,fixture_copy])
for group in ('deps','baseline','borrowed_fixture_sources','actual_fixtures'):
    values=prior[group].values() if isinstance(prior[group], dict) else prior[group]
    assert all(checked_file(Path(ref['path']),32*MIB)==ref for ref in values)
exe=w/'candidate-probe'
cmd=prior['commands']['build-probe']['argv'].copy()
assert cmd[cmd.index('-o')-1]==str(initial/'candidate129.rs')
cmd[cmd.index('-o')-1]=str(local)
cmd[cmd.index('-o')+1]=str(exe)
try:
    assert run('build-probe',cmd)==0
    record['probe']=checked_file(exe,24*MIB)
    packet.append(exe)
    assert run('compare',[str(exe),*(ref['path'] for ref in prior['actual_fixtures'])])==0
    record['comparison']=[json.loads(line) for line in read(w/'compare.stdout').splitlines()]
    assert len(record['comparison'])==3 and record['comparison'][-1]['same_exact_observations']
    print(json.dumps(record['comparison']),flush=True)
finally:
    assert verify(R,F/'evidence',manifest)==sources
    assert checked_file(lib,24*MIB)==prior['candidate_library']
    assert read(local)==read(src) and checked_file(src,MIB)==record['harness']
    assert read(fixture_copy)==read(ref_source)+suffix
    assert checked_file(ref_path,MIB)==record['initial_receipt']
    for group in ('deps','baseline','borrowed_fixture_sources','actual_fixtures'):
        values=prior[group].values() if isinstance(prior[group], dict) else prior[group]
        assert all(checked_file(Path(ref['path']),32*MIB)==ref for ref in values)
    record['source_unchanged']=True
    record['local_peak_bytes']=peak
    result=w/'result.json'
    result.write_text(json.dumps(record,indent=2)+'\n')
    sync_retained([*packet,result],{w,w.parent,*(path.parent for path in packet)})
