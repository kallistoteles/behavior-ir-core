import json,hashlib,platform
from pathlib import Path
root=Path('/data/repos/behavior-ir-core-033/specs/038-core-production-readiness/evidence')
reg=json.loads((root/'journal134/result.json').read_bytes())
fault=json.loads((root/'journal134-fault/result.json').read_bytes())
def stream(scope,receipt,name):
 row=receipt['commands'][name]['stdout']
 body=(root/scope/(name+'.stdout.txt')).read_bytes()
 assert hashlib.sha256(body).hexdigest()==row['sha256']
 return body
normal=stream('journal134',reg,'journal_backend')
green=stream('journal134-fault',fault,'fault-enabled')
red=stream('journal134-fault',fault,'fault-disabled')
assert sum(line.endswith(b'... ok') for line in normal.splitlines())==23
assert sum(line.endswith(b'... ok') for line in green.splitlines())==6
assert b'operation/before-staging' in red and b'Some(0)' in red and b'Some(86)' in red
assert all(c['group_empty'] and c['exit_code']==0 and c['stop_reason'] is None for c in reg['commands'].values())
assert all(c['group_empty'] and c['exit_code']==(101 if n=='fault-disabled' else 0) and c['stop_reason'] is None for n,c in fault['commands'].items())
assert fault['original_libraries']=={k:reg['dependency_inputs'][k] for k in ('behavior_core','behavior_store','behavior_verify')}
source=Path(fault['journal_baseline']['path']).read_bytes()
special=Path(fault['journal_fault_build']['path']).read_bytes()
assert hashlib.sha256(source).hexdigest()==fault['journal_baseline']['sha256']
assert hashlib.sha256(special).hexdigest()==fault['journal_fault_build']['sha256']
assert source==special.replace(b'#[cfg(any(test, core038_journal_fault134))]',b'#[cfg(test)]')
harness=Path(fault['harness']['path']).read_bytes()
assert hashlib.sha256(harness).hexdigest()==fault['harness']['sha256']
assert b'const CRASH_STAGES: &[&str]' in harness and harness.count(b'.contains(&stage)')==4
assert harness.count(b'.env("BEHAVIOR_JOURNAL_TEST_ACTION", "exit")')==3
assert harness.count(b'.env("BEHAVIOR_JOURNAL_TEST_ACTION", "error")')==1
w=Path('/var/tmp/behavior-ir-core036-v2/w039')
entries=[]
for line in Path('/proc/self/mountinfo').read_text().splitlines():
 a,b=line.split(' - ',1)
 left,right=a.split(),b.split()
 mount=Path(left[4])
 if w.is_relative_to(mount): entries.append((len(mount.parts),left[4],right[0],right[1]))
mount=max(entries)
print(json.dumps(dict(journal_tests=23,fault_tests=6,process_exit_cases=72,operational_error_cases=4,
                      disabled_hook_failure_verified=True,artifact_paths_verified=True,
                      observed_normal_peak_bytes=reg['observed_temporary_peak_bytes'],
                      observed_fault_peak_bytes=fault['observed_temporary_peak_bytes'],
                      environment=dict(kernel=platform.release(),arch=platform.machine(),
                                       mount=mount[1],filesystem=mount[2],device=mount[3]))))