"""Native paired replay comparison with exact captured source and dependencies."""
import hashlib
import json
import os
from pathlib import Path
import resource
import re
import signal
import subprocess
import sys
import time

R = Path('/data/repos/behavior-ir-core-033')
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, GateRunner37, allocation_check
from run import select_profile, select_allocation
from guarded_storage079 import footprints, observe, admit
from admission_native081 import checked_file, checked_tool


from source_manifest import verify
import retain
MIB=1024**2
loc=Path(__file__).absolute().parent
assert Path(retain.__file__).absolute()==loc/'retain.py'
assert not guarded(P/'active-tree.json').exists()
allocation=select_allocation(F, sys.argv[1] if len(sys.argv)>1 else 'phase116')
p, ph=select_profile(F,'core-work10g75-root6g-data3792-active')
gate=GateRunner37(profile_path=p,expected_sha=ph,allocation_path=allocation)
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
for kind,bound in [(resource.RLIMIT_AS,8*1024**3),(resource.RLIMIT_CPU,420),
                   (resource.RLIMIT_FSIZE,32*MIB),(resource.RLIMIT_CORE,0)]:
    resource.setrlimit(kind,(bound,bound))
usage,free=observe(gate)
ram=retain.active_ram()
ram['failed-build']=Path('/dev/shm/core038-replay144')
charged={**usage,'temporary':usage['temporary']+sum(footprints(ram).values())}
reserve=4*1024**3
planned=33*MIB
limits={**gate.limits,'root_admission_bytes':reserve,'root_stop_bytes':reserve}
admit(limits,charged,free,temporary_growth=planned,evidence_growth=4096,data_growth=4096)
work=guarded(Path('/dev/shm/core038-replay144-retry'))
work.mkdir(mode=0o700)
temp=work/'scratch'
inputs=work/'inputs'
temp.mkdir()
inputs.mkdir()
old_path=E/'recovery133/result.json'
old=json.loads(read(old_path))
manifest=old['native_source_manifest']
native=verify(R,E,manifest)
assert len(native)==1631
assert all(x['group_empty'] and x['stop_reason'] is None and x['exit_code']==0 for x in old['commands'].values())
typed_path=Path('/dev/shm/core038-transition139-handoff-retry/result.json')
typed=json.loads(read(typed_path))
assert typed['status']=='passed' and typed['native_source_manifest']==manifest
base=typed['bindings']['behavior_core']
serde=typed['bindings']['serde_json']
assert base['sha256']==old['built_artifacts']['behavior_core']['sha256']
assert checked_file(Path(base['path']),32*MIB)==base and checked_file(Path(serde['path']),32*MIB)==serde
candidate_root=Path('/dev/shm/core038-endpoint143-replay-candidate')
record=checked_file(candidate_root/'record.rs',MIB)
target_record=json.loads(read(candidate_root/'source.json'))
assert record['sha256']==target_record['sha256']
assert old['staged'][target_record['path']]==target_record['baseline']
pub=json.loads(read(E/'research-status143-publication001.json'))
assert pub['branch_head_verified'] and pub['commit']=='dc3662945efb65dd786bc4786a5086b444f6b6ac'
custody=Path('/dev/shm/core038-replay144-custody/result.json')
assert json.loads(read(custody))['exact_bytes_retained']
source=work/'compare.rs'
source.write_bytes(read(loc/'compare.rs'))
assert checked_file(source,MIB)['sha256']==checked_file(loc/'compare.rs',MIB)['sha256']
fixtures={}
baseline=P/'tmp/endpoint128-profile-filtered'
frozen={r['name']:r for r in json.loads(read(baseline/'result.json'))['non_timing_products']}
for name,rel in [('finish.json','journal/operation-operation-0000.json'),
                 ('activate.json','journal/operation-operation-0001.json')]:
    path=guarded(baseline/'products'/rel)
    ref=checked_file(path,MIB)
    assert all(ref[k]==frozen[rel][k] for k in ('sha256','bytes'))
    place=inputs/name
    place.write_bytes(read(path))
    fixtures[name]=dict(original=ref,staged=checked_file(place,MIB))
cfg=json.loads(read(F/'inputs/tools.json'))['native']
compiler=checked_tool(cfg['rustc'])
linker=checked_tool(cfg['cc'])
deps=P/'target/release/deps'
type_root=typed_path.parent
sandbox=[typed['bwrap']['path'],'--unshare-all','--die-with-parent','--new-session','--clearenv',
         '--dev','/dev','--proc','/proc','--ro-bind','/nix/store','/nix/store']
for path in (deps,type_root):
    sandbox.extend(('--ro-bind',str(path),str(path)))
sandbox.extend(('--bind',str(work),str(work),'--chdir',str(work),'--setenv','TMPDIR',str(temp)))
status='incomplete'
records=[]
phase=dict(format='core038.endpoint144-paired-replay.v1',
           scope='Exact staged one-file Core build and old/new replay comparison on two captured inputs.',
           controller=checked_file(Path(__file__),MIB),probe=checked_file(loc/'compare.rs',MIB),
           profile_sha256=ph,allocation=checked_file(allocation,MIB),manifest=manifest,
           previous=[checked_file(path,MIB) for path in (old_path,typed_path,custody)],
           fixtures=fixtures,bounds=dict(root=reserve,additional_tmpfs=planned,free=free,charged=charged),
           commands={},whole_product_complete=False)
with (work/'prospective.json').open('x') as out:
    json.dump(phase,out,indent=2)
    out.flush()
    os.fsync(out.fileno())
print('paired Core diagnostic admitted',charged['temporary'],flush=True)
peak=0
def watch():
    global peak
    allocation_check(allocation)
    peak=max(peak,footprints({'work':work})['work'])
    if peak>planned-2*MIB:
        raise ValueError(f'TmpfsStopMargin {peak}')
    for path, limit in ((P,reserve),(R,gate.limits['data_stop_bytes']),(work,64*MIB)):
        x=os.statvfs(path)
        if x.f_bavail*x.f_frsize<limit:
            raise ValueError('PhysicalFreeFloor')
    line=next(x for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:'))
    if int(line.split()[1])*1024<limits['host_available_stop_bytes']:
        raise ValueError('HostMemoryFloor')

def execute(label,args,env=None):
    stdout,stderr=work/(label+'.stdout'),work/(label+'.stderr')
    start=time.monotonic()
    stop=None
    options=[]
    for name,value in (env or {}).items():
        options.extend(('--setenv',name,value))
    cmd=[*sandbox,*options,'--',*args]
    with stdout.open('xb') as out,stderr.open('xb') as err:
        proc=subprocess.Popen(cmd,stdout=out,stderr=err,stdin=subprocess.DEVNULL,start_new_session=True)
        while proc.poll() is None:
            try:
                watch()
                if time.monotonic()-start>180:
                    raise ValueError('ChildDeadline')
            except BaseException as ex:
                stop=f'{type(ex).__name__}:{ex}'
                try:
                    os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
                break
            time.sleep(.15)
        code=proc.wait(timeout=5)
    try:
        os.killpg(proc.pid,0)
    except ProcessLookupError:
        closed=True
    else:
        os.killpg(proc.pid,signal.SIGKILL)
        closed=False
    phase['commands'][label]=dict(argv=cmd,exit_code=code,group_empty=closed,stop_reason=stop,
                                  stdout=checked_file(stdout,MIB),stderr=checked_file(stderr,MIB))
    print(label,code,stop,peak,flush=True)
    if stop or code:
        print(read(stderr)[-4700:].decode(errors='replace'),flush=True)
    assert code==0 and closed and not stop
    watch()
    return stdout


staged={}
orig={}
linked={}
artifacts={'original_core':base}
try:
    prefix='crates/behavior-core/'
    core=work/'subject'/prefix
    for rel,ref in sorted(old['staged'].items()):
        if not rel.startswith(prefix+'src/'):
            continue
        selected=record if rel==target_record['path'] else ref
        path=guarded(Path(selected['path']))
        assert checked_file(path,4*MIB)==selected
        staged_path=guarded(work/'subject'/rel)
        staged_path.parent.mkdir(parents=True,exist_ok=True)
        staged_path.write_bytes(read(path))
        orig[str(path)]=selected
        staged[rel]=checked_file(staged_path,4*MIB)
    assert len(staged)==40
    assert {rel for rel,x in staged.items() if x['sha256']!=old['staged'][rel]['sha256']}=={target_record['path']}
    args=old['commands']['build-behavior_core']['argv'].copy()
    assert args[0]==compiler['path'] and args[1:3]==['--crate-name','behavior_core']
    i,=(i for i,x in enumerate(args) if x.endswith('/src/lib.rs'))
    args[i]=str(core/'src/lib.rs')
    library=work/'libbehavior_core.rlib'
    args[args.index('-o')+1]=str(library)
    for i,flag in enumerate(args):
        if flag=='--extern':
            name,path=args[i+1].split('=',1)
            assert Path(path).parent==deps
            linked[path]=checked_file(Path(path),32*MIB)
            assert linked[path]==old['dependency_inputs'][path]
        elif flag.startswith('-Cmetadata=recovery133_'):
            args[i]=flag.replace('recovery133_','replay144_',1)
        elif flag.startswith('-Ldependency=/dev/shm/behavior-core133-recovery-'):
            args[i]=f'-Ldependency={work}'
    # Recover the exact package-version stamp used by the original Cargo build.
    recipe=old['recipe_logs']['behavior_core']
    recipe_path=guarded(Path(recipe['path']))
    assert checked_file(recipe_path,8*MIB)==recipe
    needle=compiler['path']+' --crate-name behavior_core '
    line,=(line for line in read(recipe_path).decode().splitlines() if needle in line)
    version,=re.findall(r'\bCARGO_PKG_VERSION=([.0-9]+)',line)
    phase['cargo_version_source']=recipe
    execute('compile-core',args,{'CARGO_PKG_VERSION':version,'CARGO_MANIFEST_DIR':str(core)})
    artifacts['candidate_core']=checked_file(library,32*MIB)
    assert artifacts['candidate_core']['sha256']!=base['sha256']
    target=work/'compare'
    args=[compiler['path'],str(source),'--edition=2024','-Copt-level=3','-Cstrip=symbols',
          '-Coverflow-checks=yes',f'-Clinker={linker["path"]}',f'-Ldependency={deps}',
          f'-Ldependency={type_root}',f'-Ldependency={work}','-o',str(target),
          '--extern',f'original_core={base["path"]}','--extern',f'trial_core={library}',
          '--extern',f'serde_json={serde["path"]}']
    execute('compile-probe',args)
    artifacts['probe']=checked_file(target,16*MIB)
    records=json.loads(read(execute('compare',[str(target)])))
    assert len(records)==2
    for r in records:
        assert len(r['controls'])==47 and len(r['phases'])==3 and r['iterations']==8
        assert all(len(x['pairs_ns'])==7 for x in r['phases'])
    status='passed'
finally:
    assert verify(R,E,manifest)==native
    for group in (orig,staged,linked,artifacts):
        assert all(checked_file(Path(v['path']),32*MIB)==v for v in group.values())
    assert checked_file(Path(serde['path']),32*MIB)==serde
    assert all(checked_file(Path(v['path']),MIB)==v for x in fixtures.values() for v in x.values())
    phase.update(status=status,records=records,peak_tmpfs_bytes=peak,
                 staged=staged,inputs=orig,dependencies=linked,artifacts=artifacts)
    path=work/'result.json'
    with path.open('x') as out:
        json.dump(phase,out,indent=2)
        out.flush()
        os.fsync(out.fileno())
    print(status,path,flush=True)
