"""Run the actual Journal fault tests against an isolated fault-enabled Store library."""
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
sys.path[:0]=[str(R/'experiments/kernel037'), str(F/'inputs')]
from runner import read,guarded,allocation_check,GateRunner37
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit,footprints
from admission_native081 import checked_file,checked_tool
from retention_io068 import sync_retained
from source_manifest import verify

MIB=1024**2
uid=os.getuid()
assert not guarded(P/'active-tree.json').exists()
allocation=select_allocation(F,'phase84')
allocation_check(allocation)
profile,profile_sha=select_profile(F,'core-work10g75-root6g-data3792-active')
g=GateRunner37(profile_path=profile,expected_sha=profile_sha,allocation_path=allocation)
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
resource.setrlimit(resource.RLIMIT_CPU,(360,360))
resource.setrlimit(resource.RLIMIT_AS,(8*1024**3,)*2)
resource.setrlimit(resource.RLIMIT_FSIZE,(32*MIB,)*2)
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
usage,free=observe(g)
roots={f'tmpfs{i}':Path('/dev/shm')/f'behavior-core{suffix}-{uid}' for i,suffix in enumerate(
     ('133-recovery','132-content-retry','132-content','131-commit','130-replay','129-typed','129-typed-checked','129-typed-resumed','129-endpoint-checked'))}
charged=sum(footprints({k:v for k,v in roots.items() if v.exists()}).values())
admit(g.limits,{**usage,'temporary':usage['temporary']+charged},free,
      temporary_growth=58*MIB,evidence_growth=196608,data_growth=196608)
w=guarded(Path('/dev/shm')/f'behavior-core134-journal-fault-{uid}')
w.mkdir(mode=0o700)
disk=guarded(P/'tmp/journal134-fault')
disk.mkdir(mode=0o700)
scratch=disk/'scratch'
scratch.mkdir()
e=E/'journal134-fault'
e.mkdir()
endpoint=E/'recovery133/result.json'
previous=E/'journal134/result.json'
d=json.loads(read(endpoint))
normal=json.loads(read(previous))
assert d['source_unchanged'] and d['exact_unchanged_products']==22
assert normal['commands']['journal_backend']['exit_code']==0 and normal['commands']['journal_backend']['group_empty']
source_manifest=d['native_source_manifest']
source_files=verify(R,E,source_manifest)
assert len(source_files)==1631
profile_tools=json.loads(read(F/'inputs/tools.json'))['native']
compiler=checked_tool(profile_tools['rustc'])
linker=checked_tool(profile_tools['cc'])
base={name:d['built_artifacts'][name] for name in ('behavior_core','behavior_verify','behavior_store')}
assert all(checked_file(Path(row['path']),32*MIB)==row for row in base.values())
release=guarded(P/'target/release/deps')
[serde]=[v for path,v in d['dependency_inputs'].items() if Path(path).name.startswith('libserde_json-') and path.endswith('.rlib')]
assert checked_file(Path(serde['path']),32*MIB)==serde
base_overlay=Path(base['behavior_store']['path']).parent/'sources'
overlay=w/'sources'
prefix='crates/behavior-store/'
journal=prefix+'src/journal.rs'
fixture='tests/fixtures/governance-v2/evidence-policy-none.json'
original=read(guarded(base_overlay/journal))
assert original==read(guarded(R/journal))
original_text=original.decode()
old_guard='''fn boundary(_stage: &str, _filename: &str) -> Result<(), BackendError> {
    #[cfg(test)]'''
fault_guard='''fn boundary(_stage: &str, _filename: &str) -> Result<(), BackendError> {
    #[cfg(any(test, core038_journal_fault134))]'''
assert original_text.count(old_guard)==1
special=original_text.replace(old_guard,fault_guard)
assert special.replace(fault_guard,old_guard)==original_text
source_subset={}
staged={}
for rel,row in sorted(d['staged'].items()):
    if not rel.startswith((prefix,'tests/fixtures/')):
        continue
    path=guarded(base_overlay/rel)
    assert checked_file(path,4*MIB)==row
    raw=read(path)
    target=guarded(overlay/rel)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(special.encode() if rel==journal else raw)
    source_subset[rel]=row
    staged[rel]=checked_file(target,4*MIB)
assert journal in staged and fixture in staged
assert all(staged[k]['sha256']==v['sha256'] for k,v in source_subset.items() if k!=journal)

# Keep the six existing tests and their shared public-interface setup. The only
# changes to their text resolve the external crate name and embedded file paths.
start=original_text.index('    const CRASH_STAGES:')
first_stop=original_text.index('    #[test]\n    fn one_journal_publication_checks_its_complete_product_once',start)
second_start=original_text.index('    // This runs normally as a no-op in the suite.',first_stop)
last=original_text.rfind('\n}')
fragments=original_text[start:first_stop]+original_text[second_start:last]
test_names=[
 'crash_matrix_exercises_every_declared_publication_boundary',
 'crash_worker',
 'migration_response_survives_real_process_exits',
 'operation_response_survives_real_process_exits',
 'publication_crash_boundaries',
 'operational_errors_preserve_uncertain_acceptance_and_exact_retry',
]
assert fragments.count('    #[test]')==len(test_names)
for test in test_names:
    assert fragments.count('    fn '+test+'(')==1
before_journal='include_str!("journal.rs")'
after_journal='include_str!(concat!(env!("CORE038_JOURNAL_FAULT_TOP"),"/crates/behavior-store/src/journal.rs"))'
before_fixture='include_str!("../../../'+fixture+'")'
after_fixture='include_str!(concat!(env!("CORE038_JOURNAL_FAULT_TOP"),"/'+fixture+'"))'
assert fragments.count(before_journal)==fragments.count(before_fixture)==1
adapted=fragments.replace('crate::','behavior_store::').replace(before_journal,after_journal).replace(before_fixture,after_fixture)
assert adapted.replace(after_journal,before_journal).replace(after_fixture,before_fixture).replace('behavior_store::','crate::')==fragments
harness=w/'fault_tests.rs'
harness.write_text('''#![cfg(target_os = "linux")]
mod journal {
mod tests {
    use behavior_store::{Backend, Store};
    use behavior_store::documents::{CommitBundle, EvidencePolicy, SeedEntity};
    use behavior_store::journal::JournalBackend;
    use behavior_core::semantic::module::Module;
    use serde_json::json;
    use std::collections::BTreeMap;
    use std::os::unix::fs::PermissionsExt;
    use std::path::{Path, PathBuf};
    use std::sync::atomic::{AtomicU64, Ordering};
    static NEXT: AtomicU64 = AtomicU64::new(0);
'''+adapted+'\n}\n}\n')
artifacts={}
commands={}
streams={}
peak=0
env={k:v for k,v in os.environ.items() if not k.startswith('BEHAVIOR_JOURNAL_TEST_')}
env.update(TMPDIR=str(scratch),CORE038_JOURNAL_FAULT_TOP=str(overlay),
           CARGO_MANIFEST_DIR=str(overlay/prefix))
def guard_growth():
    global peak
    allocation_check(allocation)
    used=sum(footprints({'ram':w,'disk':disk}).values())
    peak=max(used,peak)
    if used>52*MIB:
        raise ValueError(f'FaultScopeStopMargin {used}')
    if usage['temporary']+charged+used>g.limits['temporary_bytes']:
        raise ValueError('AggregateTemporaryLimit')
    if sum(usage.values())+charged+used>g.limits['combined_bytes']:
        raise ValueError('AggregateStorageLimit')
    for p,k in ((P,'root_stop_bytes'),(R,'data_stop_bytes')):
        fs=os.statvfs(p)
        if fs.f_bavail*fs.f_frsize<g.limits[k]:
            raise ValueError('PhysicalFreeFloor')
    line=next(x for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:'))
    if int(line.split()[1])*1024<g.limits['host_available_stop_bytes']:
        raise ValueError('HostMemoryFloor')

def execute(label,argv,expected=0):
    stdout=disk/(label+'.stdout')
    stderr=disk/(label+'.stderr')
    start=time.monotonic()
    stop=None
    with stdout.open('xb') as out,stderr.open('xb') as err:
        proc=subprocess.Popen(argv,cwd=w,env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=err,start_new_session=True)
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
    commands[label]=dict(argv=argv,exit_code=code,stop_reason=stop,group_empty=empty,
                         stdout=checked_file(stdout,MIB),stderr=checked_file(stderr,MIB))
    for label2,p in [('stdout',stdout),('stderr',stderr)]:
        data=read(p)
        if data:
            t=e/f'{label}.{label2}.txt'
            t.write_bytes(data)
            streams[t.name]=checked_file(t,MIB)
            print(data[-3700:].decode(errors='replace'),flush=True)
    guard_growth()
    assert code==expected and empty and stop is None

def build_suite(label,store):
    out=w/label
    deps={**base,'behavior_store':store,'serde_json':serde}
    args=[compiler['path'],'--test',str(harness),'--edition=2024','-Copt-level=1',
          '-Cdebug-assertions=yes','-Coverflow-checks=yes','-Ccodegen-units=1','-Cstrip=symbols',
          '-Ldependency='+str(base_overlay.parent),'-Ldependency='+str(w),'-Ldependency='+str(release),
          '-Clinker='+linker['path'],'-o',str(out)]
    for name,row in deps.items():
        args.extend(('--extern',f'{name}={row["path"]}'))
    execute('build-'+label,args)
    artifacts[label]=checked_file(out,32*MIB)
    return out

try:
    negative=build_suite('fault-disabled',base['behavior_store'])
    execute('fault-disabled',[str(negative),'--exact','journal::tests::operation_response_survives_real_process_exits','--test-threads=1'],101)
    red=read(disk/'fault-disabled.stdout')
    assert all(mark in red for mark in (b'FAILED',b'Some(0)',b'Some(86)',b'operation/before-staging'))

    store_out=w/'libbehavior_store.rlib'
    command=d['commands']['build-behavior_store']['argv']
    old_source=str(base_overlay/prefix/'src/lib.rs')
    assert command.count(old_source)==1 and command.count(base['behavior_store']['path'])==1
    args=[str(overlay/prefix/'src/lib.rs') if item==old_source else
          str(store_out) if item==base['behavior_store']['path'] else
          '-Cmetadata=journal_fault134' if item.startswith('-Cmetadata=') else item for item in command]
    args.extend(('--cfg','core038_journal_fault134','--check-cfg=cfg(core038_journal_fault134)','-Ldependency='+str(w)))
    execute('build-fault-store',args)
    artifacts['fault_store']=checked_file(store_out,32*MIB)
    assert artifacts['fault_store']['sha256']!=base['behavior_store']['sha256']
    positive=build_suite('fault-enabled',artifacts['fault_store'])
    execute('fault-enabled',[str(positive),'--test-threads=1'])
    green=read(disk/'fault-enabled.stdout')
    assert b'6 passed; 0 failed' in green
    assert all(('journal::tests::'+name+' ... ok').encode() in green for name in test_names)
finally:
    assert verify(R,E,source_manifest)==source_files
    assert all(checked_file(Path(v['path']),4*MIB)==v for v in staged.values())
    assert all(checked_file(Path(v['path']),4*MIB)==v for v in source_subset.values())
    assert all(checked_file(Path(v['path']),32*MIB)==v for v in base.values())
    assert all(checked_file(Path(v['path']),32*MIB)==v for v in artifacts.values())
    result=e/'result.json'
    result.write_text(json.dumps(dict(format='core038.journal134-fault-tests.v1',
           profile_sha256=profile_sha,endpoint=checked_file(endpoint,MIB),normal_suite=checked_file(previous,MIB),
           native_source_manifest=source_manifest,controller=checked_file(Path(__file__),MIB),
           journal_baseline=source_subset[journal],journal_fault_build=staged[journal],staged_sources=staged,
           original_inputs=source_subset,harness=checked_file(harness,MIB),selected_tests=test_names,
           original_libraries=base,serde=serde,artifacts=artifacts,commands=commands,streams=streams,
           prospective=dict(usage=usage,free=free,charged_tmpfs=charged,declared_bytes=58*MIB,stop_sample_bytes=52*MIB),
           observed_temporary_peak_bytes=peak,whole_product_complete=False),indent=2)+'\n')
    sync_retained([result,*[e/key for key in streams]],{e,E})
