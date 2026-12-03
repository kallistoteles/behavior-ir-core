"""Derive current Native quality only from a complete closed ownership-candidate gate."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed
from source_manifest import verify
from endpoint_baseline import executable_digest

sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))
mode = sys.argv[1]
assert mode in ['write', 'check']
run = sys.argv[2] if len(sys.argv) > 2 else 'canonical-044'
assert re.fullmatch('canonical-[0-9]{3}', run)
receipt_raw = read(E / run / 'receipt.json')
after_raw = read(E / (run + '-source-after.json'))
subject_raw = read(E / (run + '-subject.json'))
receipt, after, subject = map(json.loads, [receipt_raw, after_raw, subject_raw])
require_closed(receipt, after, {0})
assert (len(subject_raw), sha(subject_raw)) == (receipt['source_subject_ref']['bytes'], receipt['source_subject_ref']['sha256'])
assert subject['argv'] == [str(R / 'scripts/gates.sh')]
assert after['manifest'] == {key: value for key, value in subject['files_manifest'].items() if key != 'root_id'}
refs = verify(R, E, subject['files_manifest'])
previous_quality = load(E / 'current-native-quality-017.json')
previous = {row['path']: row for row in load(E / previous_quality['files_manifest']['path'])}
current = {row['path']: row for row in refs}
added = sorted(set(current) - set(previous))
changed = sorted(path for path in set(current) & set(previous) if current[path] != previous[path])
assert not set(previous) - set(current)
assert added == ['crates/behavior-store/tests/shared_records.rs']
assert changed == ['crates/behavior-store/src/journal.rs', 'crates/behavior-store/src/lib.rs',
                   'crates/behavior-store/src/memory.rs', 'crates/behavior-store/src/store.rs',
                   'crates/behavior-store/src/store/session.rs', 'crates/behavior-store/src/store/session/migration.rs']
frame = load(E / 'shared-record-source065001.json')
assert {row['path'] for row in frame['files']} == set(added + changed)
for row in frame['files']:
    raw = read(Path(row['after']['path']))
    assert (len(raw), sha(raw)) == (row['after']['bytes'], row['after']['sha256'])
    assert raw == read(R / row['path'])
for path in changed:
    raw = subprocess.check_output(['git', 'show', 'b955dfa5965df05564ac590c200963b10935d341:' + path], cwd=R)
    assert (len(raw), sha(raw)) == (previous[path]['bytes'], previous[path]['sha256'])
for control in ['shared-record-work-green002', 'shared-record-integrity001']:
    require_closed(load(E / control / 'receipt.json'), load(E / (control + '-source-after.json')), {0})
    assert load(E / (control + '-subject.json'))['files_manifest'] == subject['files_manifest']
stdout_raw, stderr_raw = read(E / run / 'stdout.txt'), read(E / run / 'stderr.txt')
assert sha(stdout_raw) == receipt['stdout_sha256'] and sha(stderr_raw) == receipt['stderr_sha256']
stdout, stderr = stdout_raw.decode(), stderr_raw.decode()
stages = re.findall(r'^gates: (.+)$', stderr, re.M)
assert stages == ['cargo fmt', 'clippy', 'cargo test', 'prepared state work', 'incremental validation work',
                  'cargo build', 'determinism check', 'boundary', 'public surface', 'external consumer',
                  'workflows', 'terms', 'script tests', 'OK']
groups = re.findall(r'test result: (\w+)\. (\d+) passed; (\d+) failed; (\d+) ignored', stdout)
assert groups and all(group[0] == 'ok' and int(group[2]) == 0 for group in groups)
python = [{'tests': int(count), 'reported_seconds': float(seconds)} for count, seconds in re.findall(r'Ran (\d+) tests in ([0-9.]+)s', stderr)]
assert [row['tests'] for row in python] == [11, 31]
assert 'check-public-surface: OK (150 items)' in stdout
applications = []
for path in [P / 'target/debug/behavior', P / 'target/consumer/debug/examples/durable_commands']:
    path = guarded(path)
    applications.append(dict(path=str(path), bytes=path.stat().st_size, sha256=executable_digest(path)))
result = dict(format='core038.current-native-quality.v1', run=run, source_git_parent=subject['git_commit'],
              canonical_gate_passed=True, receipt_sha256=sha(receipt_raw), subject_sha256=sha(subject_raw),
              source_after_sha256=sha(after_raw), files_manifest=subject['files_manifest'], native_input_files_rechecked=len(refs),
              stages=stages, completed_gate_count=13, rust_test_pass_occurrences=sum(int(group[1]) for group in groups),
              rust_test_failed_occurrences=0, preexisting_ignored_occurrences=sum(int(group[3]) for group in groups),
              test_result_groups=len(groups), python_tests=sum(row['tests'] for row in python), python_suites=python,
              wall_ns=receipt['wall_ns'], profile_sha256=subject['profile_sha256'], argv=subject['argv'],
              compiled_applications=applications, public_surface_items=150, previous_native_quality='evidence/current-native-quality-017.json',
              native_input_changes_since_previous=changed, native_inputs_added_since_previous=added,
              source_frame_sha256=sha(read(E / 'shared-record-source065001.json')),
              derivation_controller_sha256=sha(read(Path(__file__))),
              scope='Complete current-source canonical suite for immutable record ownership, exact six-source/one-test delta and focused actual work/integrity controls. Failed canonical042/043 remain resource failures. This is native quality, not full source/stdlib/compiler/heap refinement, P1-P8/Safety, product latency/lifecycle or independent release acceptance.',
              whole_product_complete=False)
path = guarded(E / 'current-native-quality-018.json')
if mode == 'write':
    assert not path.exists()
    path.write_text(json.dumps(result, indent=2) + '\n')
else:
    assert load(path) == result
print(json.dumps({key: result[key] for key in ['run', 'completed_gate_count', 'rust_test_pass_occurrences',
                                            'python_tests', 'native_input_files_rechecked', 'whole_product_complete']}))
