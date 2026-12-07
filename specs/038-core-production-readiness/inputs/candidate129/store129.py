"""Build the candidate through the preserved public Store bundle entry points."""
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
from store_patch129 import patch_store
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
growth = dict(cache_growth=0, temporary_growth=20*MIB, evidence_growth=128*1024,
              data_growth=128*1024)
admit(g.limits, usage, free, **growth)

w=guarded(P/'tmp/candidate129-store')
w.mkdir(mode=0o700)
env={**os.environ,'TMPDIR':str(w),'PYTHONDONTWRITEBYTECODE':'1'}
record=dict(format='core038.store-candidate-identity129.v1',prospective=dict(usage=usage,free=free,growth=growth),
            controller=checked_file(Path(__file__),MIB),commands={},whole_product_complete=False)
packet = []
runtime_cap=19*MIB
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

previous=P/'tmp/candidate129-verify'
ref_path=previous/'result.json'
prior=json.loads(read(ref_path))
assert prior['source_unchanged'] and not prior['whole_product_complete']
lib_ref=prior['candidate_library']
verify_lib=Path(lib_ref['path'])
assert checked_file(verify_lib,24*MIB)==lib_ref
assert prior['commands']['build-library']['exit_code']==0 and prior['commands']['build-library']['group_empty']
qualified=P/'tmp/candidate129-probe-checked/result.json'
probe_result=json.loads(read(qualified))
assert probe_result['candidate_library']==lib_ref and probe_result['comparison'][-1]['same_exact_observations']
assert all(c['exit_code']==0 and c['group_empty'] and c['stop_reason'] is None for c in probe_result['commands'].values())
record['verify_library']=lib_ref
record['verified_probe_receipt']=checked_file(qualified,MIB)
record['store_patch']=checked_file(HERE/'store_patch129.py',MIB)
manifest=prior['native_source_manifest']
files=verify(R,F/'evidence',manifest)
assert len(files)==1631
store='crates/behavior-store/'
subject=store+'src/documents/candidate_memo.rs'
originals={entry['path']:entry for entry in files}
cover={entry['path'] for entry in files if entry['path'].startswith(store+'src/')}
src_only=sorted(cover)
assert subject in cover
for path in src_only:
    data=read(R/path).decode()
    for embedded in re.findall(r'include_(?:str|bytes)!\(\s*"([^"]+)"',data):
        rel=os.path.normpath(str(Path(path).parent/embedded))
        assert not Path(rel).is_absolute() and '..' not in Path(rel).parts
        assert not {'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'} & set(Path(rel).parts)
        assert rel in originals,(rel,path)
        cover.add(rel)
    for embedded in re.findall(r'include_(?:str|bytes)!\(\s*concat!\(\s*env!\("CARGO_MANIFEST_DIR"\)\s*,\s*"([^"]+)"',data):
        assert embedded.startswith('/')
        rel=os.path.normpath(store+embedded.lstrip('/'))
        assert not Path(rel).is_absolute() and '..' not in Path(rel).parts
        assert not {'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'} & set(Path(rel).parts)
        assert rel in originals,(rel,path)
        cover.add(rel)
stage=w/'candidate'
stage.mkdir(mode=0o700)
env['CARGO_MANIFEST_DIR']=str(stage/store)
record['native_source_manifest']=manifest
record['staged']={}
for rel in sorted(cover):
    data=read(R/rel)
    ref=originals[rel]
    assert hashlib.sha256(data).hexdigest()==ref['sha256']
    path=stage/rel
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as stream:
        stream.write(patch_store(data) if rel==subject else data)
    record['staged'][rel]=checked_file(path,4*MIB)
    packet.append(path)
record['changed_source']=[subject]
release=P/'target/release/deps'
build_log=P/'endpoint-projects/candidate079/build001.stderr.txt'
command=next(line for line in read(build_log).decode().splitlines() if '--crate-name behavior_store ' in line)
deps=dict(re.findall(r'--extern ([a-z0-9_]+)=(\S+\.rmeta)',command))
assert set(deps)=={'behavior_core','behavior_verify','num_bigint','num_integer','num_traits','serde','serde_json','sha2','thiserror'}
deps={name:Path(path) for name,path in deps.items()}
assert all(path.parent==release for path in deps.values())
record['original_deps']={name:checked_file(path,32*MIB) for name,path in deps.items()}
deps['behavior_verify']=verify_lib
record['build_log']=checked_file(build_log,8*MIB)
baseline={'original_store':Path(prior['baseline']['behavior_store']['path']),
          'behavior_core':deps['behavior_core'].with_suffix('.rlib'),
          'serde_json':deps['serde_json'].with_suffix('.rlib')}
record['baseline']={name:checked_file(path,32*MIB) for name,path in baseline.items()}
tools=json.loads(read(F/'inputs/tools.json'))['native']
for tag in ('rustc','cc'):
    record[tag]=checked_tool(tools[tag])
harness=w/'store129.rs'
harness.write_bytes(read(HERE/harness.name))
record['harness']=checked_file(harness,MIB)
packet.append(harness)
record['actual_fixtures']=prior['actual_fixtures']
assert all(checked_file(Path(ref['path']),MIB)==ref for ref in record['actual_fixtures'])
common=[tools['rustc']['path'],'--edition=2024','-Copt-level=3','-Coverflow-checks=yes',
        '-Cdebug-assertions=no','-Ccodegen-units=16','-Cembed-bitcode=no','-Ctarget-cpu=x86-64',
        '-Ldependency='+str(release),'-Ldependency='+str(verify_lib.parent),'-Clinker='+tools['cc']['path']]
try:
    lib=w/'libbehavior_store_candidate129.rlib'
    flags=['--crate-name=behavior_store','--crate-type=rlib','-Cmetadata=candidate129_store',
           '-Cstrip=debuginfo','--check-cfg=cfg(core038_analysis)','--check-cfg=cfg(docsrs,test)',
           '--check-cfg=cfg(feature, values("validation-work"))','-Dwarnings']
    for name,path in deps.items():
        flags.extend(('--extern',f'{name}={path}'))
    assert run('build-library',[*common,*flags,str(stage/store/'src/lib.rs'),'-o',str(lib)])==0
    record['candidate_library']=checked_file(lib,24*MIB)
    assert record['candidate_library']['sha256']!=record['baseline']['original_store']['sha256']
    packet.append(lib)
    flags=['-Cstrip=symbols','--extern',f'candidate_store={lib}']
    for name,path in baseline.items():
        flags.extend(('--extern',f'{name}={path}'))
    exe=w/'store-probe'
    assert run('build-probe',[*common,*flags,str(harness),'-o',str(exe)])==0
    record['probe']=checked_file(exe,24*MIB)
    packet.append(exe)
    assert run('compare',[str(exe),*(ref['path'] for ref in record['actual_fixtures'])])==0
    record['comparison']=json.loads(read(w/'compare.stdout'))
    assert record['comparison']['complete_normalized_outputs_equal']
    print(json.dumps(record['comparison']),flush=True)
finally:
    assert verify(R,F/'evidence',manifest)==files
    assert all(checked_file(Path(ref['path']),4*MIB)==ref for ref in record['staged'].values())
    assert read(HERE/harness.name)==read(harness)
    assert checked_file(HERE/'store_patch129.py',MIB)==record['store_patch']
    assert checked_file(verify_lib,24*MIB)==lib_ref
    for group in ('original_deps','baseline','actual_fixtures'):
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
