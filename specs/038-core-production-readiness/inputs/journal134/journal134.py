"""Run the unchanged Journal suite with a separately admitted linker budget."""
import json
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time

R=Path('/data/repos/behavior-ir-core-033')
F=R/'specs/038-core-production-readiness'
E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check,GateRunner37
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit,footprints
from admission_native081 import checked_file,checked_tool
from retention_io068 import sync_retained
from source_manifest import verify

MIB=1024**2
assert not guarded(P/'active-tree.json').exists()
allocation=select_allocation(F,'phase84')
allocation_check(allocation)
profile,profile_sha=select_profile(F,'core-work10g75-root6g-data3792-active')
g=GateRunner37(profile_path=profile,expected_sha=profile_sha,allocation_path=allocation)
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
resource.setrlimit(resource.RLIMIT_CPU,(280,280))
resource.setrlimit(resource.RLIMIT_AS,(8*1024**3,)*2)
resource.setrlimit(resource.RLIMIT_FSIZE,(32*MIB,)*2)
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
usage,free=observe(g)
roots={f'tmpfs{i}':Path('/dev/shm')/f'behavior-core{suffix}-{os.getuid()}' for i,suffix in enumerate(
     ('133-recovery','132-content-retry','132-content','131-commit','130-replay','129-typed','129-typed-checked','129-typed-resumed','129-endpoint-checked'))}
charged=sum(footprints({k:v for k,v in roots.items() if v.exists()}).values())
admit(g.limits,{**usage,'temporary':usage['temporary']+charged},free,
      temporary_growth=56*MIB,evidence_growth=128*1024,data_growth=128*1024)
w=guarded(P/'tmp/journal134')
w.mkdir(mode=0o700)
scratch=w/'scratch'
scratch.mkdir()
e=E/'journal134'
e.mkdir()
endpoint=E/'recovery133/result.json'
run=json.loads(read(endpoint))
assert run['exact_unchanged_products']==22 and run['source_unchanged']
assert all(c['exit_code']==0 and c['group_empty'] and c['stop_reason'] is None for c in run['commands'].values())
source_manifest=run['native_source_manifest']
source_files=verify(R,E,source_manifest)
assert len(source_files)==1631
custody=P/'tmp/closed-journal133-custody134/result.json'
closed_scopes=json.loads(read(custody))
assert closed_scopes['bytes_and_metadata_verified']
assert closed_scopes['archive']==checked_file(Path(closed_scopes['archive']['path']),20*MIB)
artifacts=run['built_artifacts']
profile_tools=json.loads(read(F/'inputs/tools.json'))['native']
compiler=checked_tool(profile_tools['rustc'])
linker=checked_tool(profile_tools['cc'])
corej=artifacts['behavior_core']
core=Path(corej['path'])
release=guarded(P/'target/release/deps')
deps={k:artifacts[k] for k in ('behavior_core','behavior_store','behavior_verify')}
for name in ('serde_json',):
    choices=[v for path,v in run['dependency_inputs'].items() if Path(path).name.startswith(f'lib{name}-') and path.endswith('.rlib')]
    [deps[name]]=choices
assert all(checked_file(Path(d['path']),32*MIB)==d for d in deps.values())
sources={}
closed={}
evidence={}
test_artifacts={}
peak=0
def guard_growth():
    global peak
    used=sum(footprints({'test_scope':w}).values())
    peak=max(peak,used)
    if used>48*MIB:
        raise ValueError(f'TestScopeStopMargin {used}')
    if usage['temporary']+charged+used>g.limits['temporary_bytes']:
        raise ValueError('AggregateTemporaryLimit')
    if sum(usage.values())+charged+used>g.limits['combined_bytes']:
        raise ValueError('AggregateStorageLimit')
    available=next(line for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:'))
    if int(available.split()[1])*1024<g.limits['host_available_stop_bytes']:
        raise ValueError('HostAvailableMemoryFloor')
    for p,k in ((P,'root_stop_bytes'),(R,'data_stop_bytes')):
        fs=os.statvfs(p)
        assert fs.f_bavail*fs.f_frsize>=g.limits[k]
    allocation_check(allocation)
def execute(label,argv,manifest):
    stdout=w/(label+'.stdout')
    stderr=w/(label+'.stderr')
    start=time.monotonic()
    stop=None
    with stdout.open('xb') as out,stderr.open('xb') as err:
        proc=subprocess.Popen(argv,cwd=w,env={**os.environ,'TMPDIR':str(scratch),
                                           'CARGO_MANIFEST_DIR':str(manifest)},
                              stdin=subprocess.DEVNULL,stdout=out,stderr=err,start_new_session=True)
        while proc.poll() is None:
            try:
                guard_growth()
                assert time.monotonic()-start<180
            except BaseException as exc:
                stop=f'{type(exc).__name__}:{exc}'
                os.killpg(proc.pid,signal.SIGKILL)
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
    closed[label]=dict(argv=argv,exit_code=code,stop_reason=stop,group_empty=empty,
                       stdout=checked_file(stdout,MIB),stderr=checked_file(stderr,MIB))
    for label2,p in [('stdout',stdout),('stderr',stderr)]:
        data=read(p)
        if data:
            t=e/f'{label}.{label2}.txt'
            t.write_bytes(data)
            evidence[t.name]=checked_file(t,MIB)
            print(data[-3200:].decode(errors='replace'),flush=True)
    guard_growth()
    assert code==0 and empty and stop is None

try:
    for crate,name,selected in [('behavior-store','journal_backend',('behavior_core','behavior_store','behavior_verify','serde_json'))]:
        manifest=R/'crates'/crate
        source=manifest/'tests'/(name+'.rs')
        for p in (source,source.parent/'common.rs'):
            sources[str(p)]=checked_file(p,MIB)
        out=w/name
        args=[compiler['path'],'--test',str(source),'--edition=2024','-Copt-level=1','-Ccodegen-units=1',
              '-Coverflow-checks=yes','-Cdebug-assertions=yes','-Cstrip=symbols',
              '-Ldependency='+str(core.parent),'-Ldependency='+str(release),'-Clinker='+linker['path'],'-o',str(out)]
        for dep in selected:
            args.extend(('--extern',f'{dep}={deps[dep]["path"]}'))
        execute('build-'+name,args,manifest)
        execute(name,[str(out),'--test-threads=1'],manifest)
        test_artifacts[name]=checked_file(out,16*MIB)
finally:
    assert verify(R,E,source_manifest)==source_files
    assert all(checked_file(Path(path),MIB)==rec for path,rec in sources.items())
    assert all(checked_file(Path(row['path']),32*MIB)==row for row in deps.values())
    file=e/'result.json'
    file.write_text(json.dumps(dict(format='core038.journal134-native-suite.v1',
                                    profile_sha256=profile_sha,endpoint=checked_file(endpoint,MIB),
                                    controller=checked_file(Path(__file__),MIB),commands=closed,
                                    prior_stopped_receipt=checked_file(E/'recovery133-tests-final/result.json',MIB),
                                    closed_scratch_custody=checked_file(custody,MIB),
                                    native_source_manifest=source_manifest,
                                    prospective=dict(usage=usage,free=free,charged_tmpfs=charged,
                                                     temporary_growth_bytes=56*MIB,stop_sample_bytes=48*MIB),
                                    observed_temporary_peak_bytes=peak,
                                    test_profile=dict(opt_level=1,debug_assertions=True,overflow_checks=True,codegen_units=1),
                                    inputs=sources,dependency_inputs=deps,streams=evidence,test_artifacts=test_artifacts,
                                    whole_product_complete=False),indent=2)+'\n')
    sync_retained([file,*[e/key for key in evidence]],{e,E})
