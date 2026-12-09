"""Check both sides of the Journal codec with real publication and fresh-process reads."""
import json
import os
from pathlib import Path
import resource
import shlex
import signal
import subprocess
import sys
import time

R=Path('/data/repos/behavior-ir-core-033')
F=R/'specs/038-core-production-readiness'
E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
C=Path(__file__).absolute().parent
sys.path[:0]=[str(R/'experiments/kernel037'), str(F/'inputs')]
from runner import read,guarded,allocation_check,GateRunner37
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit,footprints
from admission_native081 import checked_file,checked_tool
from retention_io068 import sync_retained
from source_manifest import verify
from phase_profile_logic import require_closed

MIB=1024**2
uid=os.getuid()
mode=sys.argv[1]
assert len(sys.argv)==2 and mode in ('red','green')
assert not guarded(P/'active-tree.json').exists()
allocation=select_allocation(F,'phase106')
allocation_check(allocation)
profile,profile_sha=select_profile(F,'core-work10g75-root6g-data3792-active')
g=GateRunner37(profile_path=profile,expected_sha=profile_sha,allocation_path=allocation)
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
resource.setrlimit(resource.RLIMIT_CPU,(240,240))
resource.setrlimit(resource.RLIMIT_AS,(8*1024**3,)*2)
resource.setrlimit(resource.RLIMIT_FSIZE,(32*MIB,)*2)
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
usage,free=observe(g)
roots={f'tmpfs{i}':Path('/dev/shm')/f'behavior-core{suffix}-{uid}' for i,suffix in enumerate(
     ('134-journal-fault','133-recovery','132-content-retry','132-content','131-commit','130-replay','129-typed','129-typed-checked','129-typed-resumed','129-endpoint-checked','136-codec-red'))}
charged=sum(footprints({k:v for k,v in roots.items() if v.exists()}).values())
limit=(22 if mode=='red' else 38)*MIB
admit(g.limits,{**usage,'temporary':usage['temporary']+charged},free,
      temporary_growth=limit,evidence_growth=196608,data_growth=196608)
w=guarded(Path('/dev/shm')/f'behavior-core136-codec-{mode}-{uid}')
w.mkdir(mode=0o700)
disk=guarded(P/f'tmp/codec136-{mode}')
disk.mkdir(mode=0o700)
products=guarded(disk/'journal')
out=E/f'codec136-{mode}'
out.mkdir(mode=0o700)
base_root=P/'endpoint-projects/candidate079'
subject_path=base_root/'subject.json'
built=json.loads(read(base_root/'build-result.json'))
subject=json.loads(read(subject_path))
assert checked_file(subject_path,MIB)['sha256']==built['subject_sha256']
source_manifest=subject['native_source_manifest']
closure=[E/'candidate079-endpoint-build001/receipt.json',
         E/'candidate079-endpoint-build001-source-after.json']
require_closed(*(json.loads(read(path)) for path in closure),{0})
native=verify(R,E,source_manifest)
assert len(native)==1631
by_path={row['path']:row for row in native}
baseline_binary=P/'target/release/candidate-endpoint079'
assert checked_file(baseline_binary,32*MIB)['sha256']==built['binary_sha256']
tool_rows=json.loads(read(F/'inputs/tools.json'))['native']
compiler=checked_tool(tool_rows['rustc'])
linker=checked_tool(tool_rows['cc'])
compiler_path=compiler['path']
log_paths={name:base_root/'build001.stderr.txt' for name in ('behavior_engine','behavior_store')}
logs={name:checked_file(path,8*MIB) for name,path in log_paths.items()}
release=guarded(P/'target/release/deps')

def recipe(name):
    key=compiler_path+' --crate-name '+name+' '
    [line]=[line for line in read(log_paths[name]).decode().splitlines() if key in line]
    cmd=shlex.split(line[line.index(key):].removesuffix('`'))
    assert cmd[0]==compiler_path
    return cmd

captured=recipe('behavior_store')
engine=recipe('behavior_engine')
def extern_flags(cmd):
    return {cmd[i+1].split('=',1)[0]:Path(cmd[i+1].split('=',1)[1]) for i,x in enumerate(cmd) if x=='--extern'}
dependencies=extern_flags(captured)
engine_deps=extern_flags(engine)
original_store=engine_deps['behavior_store'].with_suffix('.rlib')
assert original_store.name=='libbehavior_store-47760f0744b7ba15.rlib'
deps={name:dependencies[name].with_suffix('.rlib') for name in ('behavior_core','serde_json','behavior_verify')}
deps['behavior_store']=original_store
assert all(path.parent==release for path in deps.values())
pinned={str(path):checked_file(path,32*MIB) for path in set(dependencies.values())|set(deps.values())}
env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','TMPDIR':str(disk)}
commands={}
artifacts={}
streams={}
stage={}
peak=0
probe=C/'roundtrip136.rs'
audited_probe=checked_file(probe,MIB)
red_receipt=E/'codec136-red/result.json'

def watch():
    global peak
    allocation_check(allocation)
    used=sum(footprints({'ram':w,'disk':disk}).values())
    peak=max(used,peak)
    if used>limit-4*MIB:
        raise ValueError(f'ObservedStopMargin {used}')
    if usage['temporary']+charged+used>g.limits['temporary_bytes']:
        raise ValueError('AggregateTemporaryLimit')
    if sum(usage.values())+charged+used>g.limits['combined_bytes']:
        raise ValueError('AggregateStorageLimit')
    for p,k in ((P,'root_stop_bytes'),(R,'data_stop_bytes')):
        fs=os.statvfs(p)
        if fs.f_bavail*fs.f_frsize<g.limits[k]:
            raise ValueError('PhysicalFreeFloor')
    line=next(row for row in Path('/proc/meminfo').read_text().splitlines() if row.startswith('MemAvailable:'))
    if int(line.split()[1])*1024<g.limits['host_available_stop_bytes']:
        raise ValueError('HostMemoryFloor')

def execute(label,argv,extra=None):
    stdout=disk/(label+'.stdout')
    stderr=disk/(label+'.stderr')
    start=time.monotonic()
    stop=None
    with stdout.open('xb') as o,stderr.open('xb') as e:
        proc=subprocess.Popen(argv,cwd=w,env={**env,**(extra or {})},stdin=subprocess.DEVNULL,
                              stdout=o,stderr=e,start_new_session=True)
        while proc.poll() is None:
            try:
                watch()
                if time.monotonic()-start>180:
                    raise ValueError('OperationDeadline')
            except BaseException as exc:
                stop=f'{type(exc).__name__}:{exc}'
                try:
                    os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:
                    pass
                break
            time.sleep(.05)
        code=proc.wait(timeout=5)
    try:
        os.killpg(proc.pid,0)
    except ProcessLookupError:
        empty=True
    else:
        os.killpg(proc.pid,signal.SIGKILL)
        empty=False
    commands[label]=dict(argv=argv,exit_code=code,stop_reason=stop,group_empty=empty,
                         stdout=checked_file(stdout,MIB),stderr=checked_file(stderr,MIB))
    for which,path in [('stdout',stdout),('stderr',stderr)]:
        raw=read(path)
        if raw:
            dest=out/(label+'.'+which+'.txt')
            dest.write_bytes(raw)
            streams[dest.name]=checked_file(dest,MIB)
            if code!=0 or stop:
                print(raw[-3500:].decode(errors='replace'),flush=True)
    guard=code==0 and empty and stop is None
    print(label,code,empty,stop,peak,flush=True)
    assert guard
    watch()
    return stdout

def altered_store():
    from patch136 import patch
    prefix='crates/behavior-store/'
    journal=prefix+'src/journal.rs'
    overlay=w/'sources'
    subset={rel for rel in by_path if rel.startswith(prefix+'src/')}
    for rel in sorted(subset):
        raw=read(R/rel)
        import re
        for quoted in re.findall(r'include_(?:str|bytes)!\(\s*"([^"]+)"',raw.decode()):
            absolute=os.path.normpath(str(Path(rel).parent/quoted))
            assert absolute in by_path
            subset.add(absolute)
        for quoted in re.findall(r'include_(?:str|bytes)!\(\s*concat!\(\s*env!\("CARGO_MANIFEST_DIR"\)\s*,\s*"([^"]+)"',raw.decode()):
            absolute=os.path.normpath(prefix+quoted.lstrip('/'))
            assert absolute in by_path
            subset.add(absolute)
    for rel in sorted(subset):
        src=R/rel
        assert checked_file(src,4*MIB)['sha256']==by_path[rel]['sha256']
        raw=read(src)
        path=guarded(overlay/rel)
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(patch(raw) if rel==journal else raw)
        stage[rel]=checked_file(path,4*MIB)
    out_path=w/'libbehavior_store.rlib'
    args=[]
    i=0
    while i<len(captured):
        token=captured[i]
        i+=1
        if token=='--out-dir':
            i+=1
            continue
        if token=='-C' and captured[i].startswith(('extra-filename=','metadata=')):
            i+=1
            continue
        if token in ('src/lib.rs',) or token.endswith('/src/lib.rs'):
            token=str(overlay/prefix/'src/lib.rs')
        if token.startswith('--emit='):
            token='--emit=link'
        args.append(token)
    args+=['-Cmetadata=codec136_guard','-Ldependency='+str(w),'-Clinker='+linker['path'],'-o',str(out_path)]
    execute('compile-guard-store',args,{'CARGO_MANIFEST_DIR':str(overlay/prefix)})
    artifacts['guard_store']=checked_file(out_path,32*MIB)
    assert artifacts['guard_store']['sha256']!=pinned[str(original_store)]['sha256']
    return out_path

observations=None
try:
    selected=deps if mode=='red' else {**deps,'behavior_store':altered_store()}
    binary=w/'roundtrip136'
    args=[compiler_path,str(probe),'--edition=2024','-Copt-level=1','-Coverflow-checks=yes',
          '-Cdebug-assertions=yes','-Cstrip=symbols','-Ldependency='+str(w),
          '-Ldependency='+str(release),'-Clinker='+linker['path'],'-o',str(binary)]
    for name in ('behavior_core','behavior_store','serde_json'):
        args.extend(('--extern',f'{name}={selected[name]}'))
    execute('compile-probe',args)
    artifacts['probe']=checked_file(binary,32*MIB)
    publication=[json.loads(line) for line in read(execute('publish',[str(binary),'publish',str(products)])).splitlines()]
    reopening=[json.loads(line) for line in read(execute('reopen',[str(binary),'reopen',str(products)])).splitlines()]
    assert len(publication)==len(reopening)==17
    pairs=list(zip(publication,reopening,strict=True))
    assert all(a['depth']==b['depth'] for a,b in pairs)
    nonrecoverable=[a['depth'] for a,b in pairs if a['accepted'] and b['outcome']=='error']
    rejected=[a['depth'] for a,b in pairs if not a['accepted'] and not a['present'] and b['outcome']=='absent']
    exact=[a['depth'] for a,b in pairs if a['accepted'] and a['present'] and b['outcome']=='exact']
    observations=dict(publish=publication,reopen=reopening,acknowledged_but_unreadable=nonrecoverable,
                      rejected_without_file=rejected,exact_roundtrip=exact)
    assert 0 in exact and 70 in exact
    if mode=='red':
        assert nonrecoverable and not rejected
        assert all('recursion limit exceeded' in b['message'] for a,b in pairs if a['depth'] in nonrecoverable)
    else:
        original=json.loads(read(red_receipt))['observations']
        assert not nonrecoverable and rejected==original['acknowledged_but_unreadable']
        assert exact==original['exact_roundtrip']
        assert all('recursion limit exceeded' in a['error'] for a,b in pairs if a['depth'] in rejected)
        for depth in exact:
            key=f'operation-diagnostic-depth-{depth}.json'
            assert read(products/key)==read(P/'tmp/codec136-red/journal'/key)
    print(json.dumps({key:value for key,value in observations.items() if key not in ('publish','reopen')}),flush=True)
finally:
    assert verify(R,E,source_manifest)==native
    assert checked_file(probe,MIB)==audited_probe
    assert all(checked_file(Path(path),32*MIB)==row for path,row in pinned.items())
    assert all(checked_file(Path(row['path']),4*MIB)==row for row in stage.values())
    result=out/'result.json'
    result.write_text(json.dumps(dict(format='core038.codec136-roundtrip.v1',mode=mode,profile_sha256=profile_sha,
        source_manifest=source_manifest,controller=checked_file(Path(__file__),MIB),probe=audited_probe,
        baseline=checked_file(subject_path,MIB),baseline_build_receipts=[checked_file(p,MIB) for p in closure],
        recipe_logs=logs,dependency_inputs=pinned,staged=stage,artifacts=artifacts,commands=commands,streams=streams,
        prospective=dict(usage=usage,free=free,charged_tmpfs=charged,declared_bytes=limit),
        observed_temporary_peak_bytes=peak,observations=observations,whole_product_complete=False),indent=2)+'\n')
    sync_retained([result,*[out/key for key in streams]],{out,E})
