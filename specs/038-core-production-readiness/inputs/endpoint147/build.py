"""Build and bind the candidate identity reuse endpoint under the scoped diagnostic profile."""
import json
import os
from pathlib import Path
import resource
import re
import signal
import subprocess
import sys
import time

R=Path('/data/repos/behavior-ir-core-033')
F=R/'specs/038-core-production-readiness'
E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import footprints,observe,admit
from admission_native081 import checked_file,checked_tool
from source_manifest import verify


sys.path.insert(0,'/dev/shm/core038-replay144-inputs')
import retain
MIB=1024**2
loc=Path(__file__).absolute().parent
import edit as candidate_edit
config_path=Path('/dev/shm/core038-endpoint145-inputs/profile.json')
scope=json.loads(read(config_path))
root=scope['root_free_floor_bytes']
planned=scope['one_build_temporary_growth_bytes']
assert not guarded(P/'active-tree.json').exists()
allocation=select_allocation(F,scope['allocation'])
p,d=select_profile(F,scope['base_profile'])
assert d==scope['preserved_base_sha256']
g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=allocation)
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
for kind,bound in [(resource.RLIMIT_AS,scope['address_space_bytes']),
                   (resource.RLIMIT_CPU,scope['bounded_children']['build_process_cpu_seconds']),
                   (resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,32*MIB)]:
    resource.setrlimit(kind,(bound,bound))
ram=retain.active_ram()
for name in ('core038-replay144','core038-replay144-retry','core038-replay144-probe',
             'core038-endpoint145-inputs','core038-endpoint145-build','core038-endpoint145-matrix',
             'core038-endpoint145-control','core038-endpoint145-publication','core038-endpoint146-inputs',
             'core038-endpoint146-baseline','core038-endpoint146-build','core038-endpoint146-instrumented',
             'core038-endpoint147-inputs'):
    ram[name]=Path('/dev/shm')/name
usage,free=observe(g)
charged={**usage,'temporary':usage['temporary']+sum(footprints(ram).values())}
admit({**g.limits,'root_admission_bytes':root,'temporary_bytes':g.limits['temporary_bytes']+scope['temporary_increase_bytes']},
      charged,free,temporary_growth=planned,evidence_growth=0,data_growth=0)
work=guarded(Path('/dev/shm/core038-endpoint147-build'))
work.mkdir(mode=0o700)
scratch=work/'scratch'
scratch.mkdir()
old_build=E/'recovery133/result.json'
type_path=Path('/dev/shm/core038-transition139-handoff-retry/result.json')
store_path=Path('/dev/shm/core038-transition139-integration/result.json')
endpoint_path=Path('/dev/shm/core038-endpoint141/result.json')
core_build_path=Path('/dev/shm/core038-replay144-retry/result.json')
core_test_path=Path('/dev/shm/core038-replay144-probe/result.json')
base=Path('/dev/shm/core038-endpoint145-build')
base_receipt=checked_file(base/'result.json',MIB)
parent_build=json.loads(read(base/'result.json'))
assert parent_build['status']=='passed'
assert all(row['exit_code']==0 and row['group_empty'] and row['stop_reason'] is None
           for row in parent_build['commands'].values())
assert all(checked_file(Path(ref['path']),32*MIB)==ref for ref in parent_build['artifacts'].values())
assert parent_build['diagnostic_profile']==checked_file(config_path,MIB)
refs=(old_build,type_path,store_path,endpoint_path,core_build_path,core_test_path)
old,typed,linked,bench,core_build,core_test=[json.loads(read(path)) for path in refs]
assert typed['status']==linked['status']==core_test['status']=='passed'
assert bench['commands']['build-candidate_endpoint079']['exit_code']==0
assert core_build['commands']['compile-core']['exit_code']==0
assert core_build['artifacts']['candidate_core']==core_test['artifacts']['candidate_core']
assert all(x['group_empty'] and x['stop_reason'] is None for record in (old,typed,linked,bench,core_build,core_test)
           for x in record['commands'].values())
manifest=old['native_source_manifest']
assert manifest==typed['native_source_manifest']==core_test['manifest']
native=verify(R,E,manifest)
assert len(native)==1631
staged={}
inputs={}
bindings={}
artifacts={'behavior_core':core_test['artifacts']['candidate_core']}
assert checked_file(Path(artifacts['behavior_core']['path']),32*MIB)==artifacts['behavior_core']
old_root=Path(old['staged']['endpoint/src/main.rs']['path']).parents[3]
assert old_root==Path('/dev/shm')/f'behavior-core133-recovery-{os.getuid()}'
endpoint=work/'src'
models=work/'model-source'
model_prefix=Path(old['commands']['build-behavior_models']['argv'][4]).parents[3]
assert model_prefix.is_relative_to(R) and model_prefix.name=='8c0849f'
engine_source=old_root/'sources/crates/behavior-engine/src/lib.rs'
verify_source=work/'sources/crates/behavior-verify/src/lib.rs'
store_source=work/'sources/crates/behavior-store/src/lib.rs'
profile_tools=json.loads(read(F/'inputs/tools.json'))['native']
compiler=checked_tool(profile_tools['rustc'])
linker=checked_tool(profile_tools['cc'])
prior=[checked_file(path,MIB) for path in refs]
deps=P/'target/release/deps'
sandbox=[typed['bwrap']['path'],'--unshare-all','--die-with-parent','--new-session','--clearenv',
         '--dev','/dev','--proc','/proc','--ro-bind','/nix/store','/nix/store']
for path in (deps,old_root,core_build_path.parent):
    sandbox.extend(('--ro-bind',str(path),str(path)))
sandbox.extend(('--bind',str(work),str(work),'--chdir',str(work),'--setenv','TMPDIR',str(scratch),
                '--setenv','TZ','UTC'))
receipt=dict(format='core038.endpoint147-candidate-identity-build.v1',profile_sha256=d,source_manifest=manifest,
             bounds=dict(root=root,temporary=planned,charged=charged,free=free),
             allocation=checked_file(allocation,MIB),diagnostic_profile=checked_file(config_path,MIB),prior=[*prior,base_receipt],
             candidate_editor=checked_file(loc/'edit.py',MIB),
             controller=checked_file(Path(__file__),MIB),compiler=compiler,linker=linker,
             commands={}, whole_product_complete=False)
with (work/'prospective.json').open('x') as out:
    json.dump(receipt,out,indent=2)
    out.flush()
    os.fsync(out.fileno())
print('release diagnostic build admitted',free,charged['temporary'],flush=True)
peak=0
def watch():
    global peak
    allocation_check(allocation)
    peak=max(peak,footprints({'work':work})['work'])
    if peak>planned-3*MIB:
        raise ValueError(f'TmpfsStopMargin:{peak}')
    for path, floor in ((P,root),(R,g.limits['data_stop_bytes']),(work,64*MIB)):
        x=os.statvfs(path)
        if x.f_bavail*x.f_frsize<floor:
            raise ValueError('PhysicalFreeFloor')
    line=next(x for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:'))
    if int(line.split()[1])*1024<g.limits['host_available_stop_bytes']:
        raise ValueError('HostMemoryFloor')

def execute(label,args,env=None):
    cmd=sandbox.copy()
    for k,v in (env or {}).items():
        cmd.extend(('--setenv',k,v))
    cmd+=['--',*args]
    stdout,stderr=work/(label+'.stdout'),work/(label+'.stderr')
    start=time.monotonic()
    stop=None
    with stdout.open('xb') as out,stderr.open('xb') as err:
        proc=subprocess.Popen(cmd,stdout=out,stderr=err,stdin=subprocess.DEVNULL,start_new_session=True)
        while proc.poll() is None:
            try:
                watch()
                if time.monotonic()-start>200:
                    raise ValueError('ChildDeadline')
            except BaseException as ex:
                stop=f'{type(ex).__name__}:{ex}'
                try:
                    os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
                break
            time.sleep(.2)
        code=proc.wait(timeout=5)
    try:
        os.killpg(proc.pid,0)
    except ProcessLookupError:
        closed=True
    else:
        os.killpg(proc.pid,signal.SIGKILL)
        closed=False
    receipt['commands'][label]=dict(argv=cmd,exit_code=code,group_empty=closed,stop_reason=stop,
                                    stdout=checked_file(stdout,MIB),stderr=checked_file(stderr,MIB))
    print(label,code,stop,peak,flush=True)
    if stop or code:
        print(read(stderr)[-4700:].decode(errors='replace'),flush=True)
    assert code==0 and closed and not stop
    watch()
    return stdout

def stage(path,target,edit=None):
    path,target=guarded(path),guarded(target)
    prior=checked_file(path,4*MIB)
    raw=read(path)
    target.parent.mkdir(parents=True,exist_ok=True)
    if edit:
        raw=edit(raw.decode()).encode()
    with target.open('xb') as out:
        out.write(raw)
    inputs[str(path)]=prior
    staged[str(target.relative_to(work))]=checked_file(target,4*MIB)

def build(name,src,env=None):
    args=old['commands']['build-'+name]['argv'].copy()
    assert args[0]==compiler['path'] and args[1:3]==['--crate-name',name]
    index,=(i for i,x in enumerate(args) if x.endswith(('/src/lib.rs','/src/main.rs')))
    args[index]=str(src)
    output=work/('endpoint' if name=='candidate_endpoint079' else 'lib'+name+'.rlib')
    args[args.index('-o')+1]=str(output)
    for i,x in enumerate(args):
        if x=='--extern':
            label,path=args[i+1].split('=',1)
            if label in artifacts:
                ref=artifacts[label]
            else:
                assert Path(path).parent==deps
                ref=old['dependency_inputs'][path]
            assert checked_file(Path(ref['path']),32*MIB)==ref
            bindings[ref['path']]=ref
            args[i+1]=f'{label}={ref["path"]}'
        elif x.startswith('-Cmetadata=recovery133_'):
            args[i]=x.replace('recovery133_','endpoint147_',1)
        elif x==f'-Ldependency={old_root}':
            args[i]=f'-Ldependency={work}'
    args+=['-Ldependency='+str(Path(artifacts['behavior_core']['path']).parent)]
    if name=='candidate_endpoint079':
        args+=['--extern','behavior_store='+artifacts['behavior_store']['path']]
    log=old['recipe_logs'][name]
    actual=guarded(Path(log['path']))
    assert checked_file(actual,8*MIB)==log
    needle=compiler['path']+' --crate-name '+name+' '
    line,=(row for row in read(actual).decode().splitlines() if needle in row)
    version,=re.findall(r'\bCARGO_PKG_VERSION=([.0-9]+)',line)
    setvars={'CARGO_MANIFEST_DIR':str(src.parent.parent),'CARGO_PKG_VERSION':version,**(env or {})}
    receipt.setdefault('cargo_version_sources',{})[name]=log
    execute('build-'+name,args,setvars)
    artifacts[name]=checked_file(output,32*MIB)
    return output


status='incomplete'
try:
    for rel,ref in sorted(old['staged'].items()):
        path=guarded(Path(ref['path']))
        if rel.startswith(('crates/behavior-engine/src/','crates/behavior-verify/src/')):
            assert checked_file(path,4*MIB)==ref==parent_build['inputs'][str(path)]
            if rel.startswith('crates/behavior-verify/src/'):
                stage(path,work/'sources'/rel,lambda content:candidate_edit.edit(rel,content))
            else:
                inputs[str(path)]=ref
        elif rel.startswith('tests/fixtures/'):
            fixture=work/'sources'/rel
            assert checked_file(path,4*MIB)==ref
            stage(path,fixture)
    for rel,ref in sorted(linked['sources'].items()):
        path=guarded(Path(ref['path']))
        if rel.startswith(('crates/behavior-store/src/','tests/fixtures/')):
            assert checked_file(path,4*MIB)==ref==parent_build['inputs'][str(path)]
            destination=work/'sources'/rel
            if destination.exists():
                assert read(destination)==read(path)
            else:
                stage(path,destination,lambda content:candidate_edit.edit(rel,content))
    for rel,ref in sorted(bench['staged'].items()):
        path=guarded(Path(ref['path']))
        assert checked_file(path,4*MIB)==ref
        parent_source=base/rel
        assert checked_file(parent_source,4*MIB)==parent_build['staged'][rel]
        assert read(parent_source)==read(path)
        stage(parent_source,work/rel)
    assert (endpoint/'main.rs').is_file() and (models/'crates/behavior-models/src/lib.rs').is_file()
    assert len(bench['staged'])>=120
    watch()
    build('behavior_verify',verify_source)
    build('behavior_store',store_source)
    build('behavior_engine',engine_source)
    build('behavior_models',models/'crates/behavior-models/src/lib.rs',old['exact_model_build_stamp'])
    binary=build('candidate_endpoint079',endpoint/'main.rs')
    assert artifacts['candidate_endpoint079']['sha256']!=parent_build['artifacts']['candidate_endpoint079']['sha256']
    status='passed'
finally:
    assert verify(R,E,manifest)==native
    assert checked_file(base/'result.json',MIB)==base_receipt
    for group in (inputs,staged,bindings,artifacts):
        assert all(checked_file(Path(x['path']),32*MIB)==x for x in group.values())
    receipt.update(status=status,staged=staged,inputs=inputs,bindings=bindings,artifacts=artifacts,
                   peak_tmpfs_bytes=peak)
    path=work/'result.json'
    with path.open('x') as out:
        json.dump(receipt,out,indent=2)
        out.flush()
        os.fsync(out.fileno())
    print(status,path,flush=True)
