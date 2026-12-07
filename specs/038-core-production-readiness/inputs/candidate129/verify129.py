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
from patch129 import patch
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
growth = dict(cache_growth=0, temporary_growth=28*MIB, evidence_growth=128*1024,
              data_growth=128*1024)
admit(g.limits, usage, free, **growth)

w=guarded(P/'tmp/candidate129-verify')
w.mkdir(mode=0o700)
env={**os.environ,'TMPDIR':str(w),'PYTHONDONTWRITEBYTECODE':'1'}
record=dict(format='core038.candidate-identity129.v1',prospective=dict(usage=usage,free=free,growth=growth),
            controller=checked_file(Path(__file__),MIB),commands={},whole_product_complete=False)
packet = []
runtime_cap=26*MIB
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

record['patch']=checked_file(HERE/'patch129.py',MIB)
quality=json.loads(read(F/'evidence/current-native-quality-022.json'))
manifest=quality['files_manifest']
files=verify(R,F/'evidence',manifest)
assert len(files)==1631
cover=[entry for entry in files if entry['path'].startswith('crates/behavior-verify/src/')]
assert cover
stage=w/'candidate'
stage.mkdir(mode=0o700)
record['native_source_manifest']=manifest
record['staged']={}
subject='governance/trusted.rs'
for entry in cover:
    original=R/entry['path']
    rel=original.relative_to(R/'crates/behavior-verify/src')
    data=read(original)
    assert hashlib.sha256(data).hexdigest()==entry['sha256']
    body=patch(data) if str(rel)==subject else data
    path=stage/rel
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as stream:
        stream.write(body)
    record['staged'][str(rel)]=checked_file(path,4*MIB)
    packet.append(path)
record['changed_source']=[subject]
current_build=P/'candidate-probe079002/build-candidate-final.stderr.txt'
from_build=next(line for line in read(current_build).decode().splitlines() if '--crate-name behavior_verify ' in line)
deps=dict(re.findall(r'--extern (behavior_core|ed25519_dalek|serde|serde_json|sha2|thiserror)=(\S+\.rmeta)',from_build))
assert set(deps)=={'behavior_core','ed25519_dalek','serde','serde_json','sha2','thiserror'}
release=P/'target/release/deps'
deps={name:Path(path) for name,path in deps.items()}
assert all(path.parent==release for path in deps.values())
record['deps']={name:checked_file(path,32*MIB) for name,path in deps.items()}
record['original_build_log']=checked_file(current_build,8*MIB)
baseline={'behavior_verify':release/'libbehavior_verify-1701f102adcfc17c.rlib',
          'behavior_store':release/'libbehavior_store-47760f0744b7ba15.rlib',
          'behavior_core':deps['behavior_core'].with_suffix('.rlib'),
          'serde_json':deps['serde_json'].with_suffix('.rlib')}
record['baseline']={name:checked_file(path,32*MIB) for name,path in baseline.items()}
tools=json.loads(read(F/'inputs/tools.json'))['native']
for tag in ('rustc','cc'):
    record[tag]=checked_tool(tools[tag])
harness=w/'candidate129.rs'
harness.write_bytes(read(HERE/harness.name))
record['harness']=checked_file(harness,MIB)
fixture_source=F/'inputs/candidate_probe079.rs'
fixture_copy=w/fixture_source.name
fixture_copy.write_bytes(read(fixture_source))
record['borrowed_fixture_sources']=[checked_file(path,MIB) for path in
        [fixture_source,R/'tests/fixtures/verify/purchase_fixed.json',
         R/'tests/fixtures/governance/approve_request.json']]
packet.extend([harness,fixture_copy])
profile=P/'tmp/endpoint128-profile-filtered'
receipt=json.loads(read(profile/'result.json'))
record['actual_fixtures']=[]
for index in range(2):
    name=f'journal/operation-operation-{index:04d}.json'
    row=next(row for row in receipt['non_timing_products'] if row['name']==name)
    ref=checked_file(profile/'products'/name,MIB)
    assert all(row[k]==ref[k] for k in ('sha256','bytes'))
    record['actual_fixtures'].append(ref)
common=[tools['rustc']['path'],'--edition=2024','-Copt-level=3','-Coverflow-checks=yes',
        '-Cdebug-assertions=no','-Ccodegen-units=16','-Cembed-bitcode=no','-Ctarget-cpu=x86-64',
        '-Ldependency='+str(release),'-Clinker='+tools['cc']['path']]
try:
    lib=w/'libbehavior_verify_candidate129.rlib'
    flags=['--crate-name=behavior_verify','--crate-type=rlib','-Cmetadata=candidate129_identity',
           '-Cstrip=debuginfo','--check-cfg=cfg(core038_analysis)','--check-cfg=cfg(docsrs,test)',
           '--check-cfg=cfg(feature, values())','-Dwarnings']
    for name,path in deps.items():
        flags.extend(('--extern',f'{name}={path}'))
    assert run('build-library',[*common,*flags,str(stage/'lib.rs'),'-o',str(lib)])==0
    record['candidate_library']=checked_file(lib,24*MIB)
    assert record['candidate_library']['sha256']!=record['baseline']['behavior_verify']['sha256']
    packet.append(lib)
    flags=['-Cstrip=symbols','--extern',f'candidate={lib}']
    for name,path in baseline.items():
        flags.extend(('--extern',f'{name}={path}'))
    exe=w/'candidate-probe'
    assert run('build-probe',[*common,*flags,str(harness),'-o',str(exe)])==0
    record['probe']=checked_file(exe,24*MIB)
    packet.append(exe)
    assert run('compare',[str(exe),*(ref['path'] for ref in record['actual_fixtures'])])==0
    record['comparison']=[json.loads(line) for line in read(w/'compare.stdout').splitlines()]
    assert len(record['comparison'])==3 and record['comparison'][-1]['same_exact_observations']
    print(json.dumps(record['comparison']),flush=True)
finally:
    assert verify(R,F/'evidence',manifest)==files
    assert all(checked_file(Path(ref['path']),4*MIB)==ref for ref in record['staged'].values())
    assert read(fixture_copy)==read(fixture_source)
    assert read(HERE/harness.name)==read(harness)
    assert checked_file(HERE/'patch129.py',MIB)==record['patch']
    for group in ('deps','baseline','borrowed_fixture_sources','actual_fixtures'):
        values=record[group]
        if isinstance(values,dict):
            values=values.values()
        assert all(checked_file(Path(ref['path']),32*MIB)==ref for ref in values)
    assert checked_file(Path(__file__),MIB)==record['controller']
    record['source_unchanged']=True
    record['local_peak_bytes']=peak
    result=w/'result.json'
    result.write_text(json.dumps(record,indent=2)+'\n')
    sync_retained([*packet,result],{w,w.parent,*(path.parent for path in packet)})
