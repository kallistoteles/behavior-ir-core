"""Derive current native quality from the complete, closed canonical041 only."""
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
from source_manifest import verify
from phase_profile_logic import require_closed
from endpoint_baseline import executable_digest

sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))
mode = sys.argv[1]
assert mode in ['write', 'check']
run = 'canonical-041'
receipt_raw = read(E / run / 'receipt.json')
after_raw = read(E / (run + '-source-after.json'))
subject_raw = read(E / (run + '-subject.json'))
receipt, after, subject = map(json.loads, [receipt_raw, after_raw, subject_raw])
require_closed(receipt, after, {0})
assert (len(subject_raw), sha(subject_raw)) == (receipt['source_subject_ref']['bytes'], receipt['source_subject_ref']['sha256'])
assert after['manifest'] == {key: value for key, value in subject['files_manifest'].items() if key != 'root_id'}
assert subject['argv'] == [str(R / 'scripts/gates.sh')]
plan = load(F / 'inputs/value-normalization-endpoint-plan-001.json')
assert subject['files_manifest'] == plan['candidate_native_source_manifest']
refs = verify(R, E, subject['files_manifest'])
previous_quality = load(E / 'current-native-quality-016.json')
previous = {row['path']: row for row in load(E / previous_quality['files_manifest']['path'])}
current = {row['path']: row for row in refs}
added = sorted(set(current) - set(previous))
changed = sorted(path for path in set(current) & set(previous) if current[path] != previous[path])
assert not set(previous) - set(current)
assert added == ['crates/behavior-core/tests/value_normalization.rs', 'crates/behavior-store/tests/value_normalization_work.rs', 'crates/behavior-verify/tests/value_normalization.rs']
assert changed == ['crates/behavior-core/src/canonical.rs', 'crates/behavior-core/src/eval/work.rs', 'crates/behavior-core/src/record.rs', 'crates/behavior-store/src/documents/candidate_memo.rs', 'crates/behavior-store/src/store/incremental/workload_tests.rs', 'crates/behavior-verify/src/governance/trusted.rs']
frame = load(E / 'value-normalization-source-001.json')
counter_frame = load(E / 'value-normalization-counter-source-001.json')
originals, values = {}, {}
source_base = guarded(P / 'value-normalization-source001')
for row in frame['files']:
    before = read(source_base / row['snapshot'])
    value = read(source_base / row['after_snapshot'])
    assert (len(before), sha(before)) == (row['bytes'], row['sha256'])
    assert (len(value), sha(value)) == (row['after_bytes'], row['after_sha256'])
    path = row['path']
    assert subprocess.check_output(['git', 'show', frame['original_git_commit'] + ':' + path], cwd=R) == before
    assert (len(before), sha(before)) == (previous[path]['bytes'], previous[path]['sha256'])
    originals[path], values[path] = before, value
counter_base = guarded(P / 'value-normalization-counter-source001')
for row in counter_frame['files']:
    before = read(counter_base / row['before_file'])
    value = read(counter_base / row['after_file'])
    assert sha(before) == row['before_sha256'] and sha(value) == row['after_sha256']
    path = row['path']
    if path in values:
        assert values[path] == before
    else:
        assert (len(before), sha(before)) == (previous[path]['bytes'], previous[path]['sha256'])
        originals[path] = before
    values[path] = value
assert set(values) == set(changed)
for path, value in values.items():
    assert read(guarded(R / path)) == value
assert frame['original_record_structural_constructor_bytes_unchanged'] is True
assert frame['all_record07_08_validation_and_following_code_bytes_unchanged'] is True
assert frame['original_candidate_validation_bytes_unchanged_after_exact_nested_constructor_inverse'] is True
stdout_raw, stderr_raw = read(E / run / 'stdout.txt'), read(E / run / 'stderr.txt')
assert sha(stdout_raw) == receipt['stdout_sha256'] and sha(stderr_raw) == receipt['stderr_sha256']
stdout, stderr = stdout_raw.decode(), stderr_raw.decode()
stages = re.findall(r'^gates: (.+)$', stderr, re.M)
expected = ['cargo fmt', 'clippy', 'cargo test', 'prepared state work', 'incremental validation work', 'cargo build', 'determinism check', 'boundary', 'public surface', 'external consumer', 'workflows', 'terms', 'script tests', 'OK']
assert stages == expected
groups = re.findall(r'test result: (\w+)\. (\d+) passed; (\d+) failed; (\d+) ignored', stdout)
assert groups and all(group[0] == 'ok' and int(group[2]) == 0 for group in groups)
python = [{'tests': int(count), 'reported_seconds': float(seconds)} for count, seconds in re.findall(r'Ran (\d+) tests in ([0-9.]+)s', stderr)]
assert [row['tests'] for row in python] == [11, 31]
assert 'check-public-surface: OK (150 items)' in stdout
applications = []
for path in [P / 'target/debug/behavior', P / 'target/consumer/debug/examples/durable_commands']:
    path = guarded(path)
    applications.append({'path': str(path), 'bytes': path.stat().st_size, 'sha256': executable_digest(path)})
result = {
    'format': 'core038.current-native-quality.v1', 'run': run,
    'source_git_parent': subject['git_commit'], 'canonical_gate_passed': True,
    'receipt_sha256': sha(receipt_raw), 'subject_sha256': sha(subject_raw),
    'source_after_sha256': sha(after_raw), 'files_manifest': subject['files_manifest'],
    'native_input_files_rechecked': len(refs), 'stages': stages, 'completed_gate_count': 13,
    'rust_test_pass_occurrences': sum(int(group[1]) for group in groups),
    'rust_test_failed_occurrences': 0, 'preexisting_ignored_occurrences': sum(int(group[3]) for group in groups),
    'test_result_groups': len(groups), 'python_tests': sum(row['tests'] for row in python), 'python_suites': python,
    'wall_ns': receipt['wall_ns'], 'profile_sha256': subject['profile_sha256'], 'argv': subject['argv'],
    'compiled_applications': applications, 'public_surface_items': 150,
    'previous_native_quality': 'evidence/current-native-quality-016.json',
    'native_input_changes_since_canonical037': changed, 'native_inputs_added_since_canonical037': added,
    'source_frames': [{'path': str((E / name).relative_to(R)), 'sha256': sha(read(E / name))}
                      for name in ['value-normalization-source-001.json', 'value-normalization-counter-source-001.json']],
    'derivation_controller_sha256': sha(read(guarded(Path(__file__)))),
    'scope': 'Full current-source thirteen-stage canonical native suite after materialized-value normalization and test-only work-counter corrections. Exact actual input manifest, output digests, source-frame composition, compiled application identities and complete process closure checked. All other prior native input bytes unchanged. Counts are pass occurrences across repeated feature/default suites, not unique cases. Earlier canonical038/canonical040 WallLimit and canonical039 two failed work-counter assertions remain failures. Historical native primitive probe library identities are not reused as current-library attestations. Complete native/compiler/serde/carrier correspondence, P1-P8/Safety, all-language comparisons, complete performance/lifecycle and independent release remain required.',
    'whole_product_complete': False,
}
path = guarded(E / 'current-native-quality-017.json')
if mode == 'write':
    assert not path.exists()
    path.write_text(json.dumps(result, indent=2) + '\n')
else:
    assert load(path) == result
print(json.dumps({key: result[key] for key in ['run', 'completed_gate_count', 'rust_test_pass_occurrences', 'rust_test_failed_occurrences', 'python_tests', 'native_input_files_rechecked', 'wall_ns', 'whole_product_complete']}))
