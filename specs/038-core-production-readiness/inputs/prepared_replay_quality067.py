"""Derive current Native quality only from a complete closed prepared-replay candidate gate."""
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
run = sys.argv[2] if len(sys.argv) > 2 else 'canonical-046'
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
previous_quality = load(E / 'current-native-quality-018.json')
previous = {row['path']: row for row in load(E / previous_quality['files_manifest']['path'])}
current = {row['path']: row for row in refs}
added = sorted(set(current) - set(previous))
changed = sorted(path for path in set(current) & set(previous) if current[path] != previous[path])
assert not set(previous) - set(current)
assert added == []
assert changed == ['crates/behavior-core/src/invocation.rs', 'crates/behavior-core/src/invocation/replay.rs']
frame = load(E / 'prepared-replay-source067001.json')
assert {row['path'] for row in frame['files']} == set(added + changed)
for row in frame['files']:
    raw = read(Path(row['after']['path']))
    assert (len(raw), sha(raw)) == (row['after']['bytes'], row['after']['sha256'])
    assert raw == read(R / row['path'])
for path in changed:
    raw = subprocess.check_output(['git', 'show', 'cd356a8d48f6bb13e1f8ef345956ea1cc818020b:' + path], cwd=R)
    assert (len(raw), sha(raw)) == (previous[path]['bytes'], previous[path]['sha256'])
for control in ['prepared-replay-work-green001', 'prepared-replay-evidence001']:
    require_closed(load(E / control / 'receipt.json'), load(E / (control + '-source-after.json')), {0})
    assert load(E / (control + '-subject.json'))['files_manifest'] == subject['files_manifest']
for control, count in [('prepared-replay-work-green001', 6), ('prepared-replay-evidence001', 32)]:
    output = read(E / control / 'stdout.txt').decode()
    assert f'test result: ok. {count} passed; 0 failed' in output
red = 'prepared-replay-work-red001'
red_receipt = load(E / red / 'receipt.json')
require_closed(red_receipt, load(E / (red + '-source-after.json')), {101})
red_subject_raw = read(E / (red + '-subject.json'))
assert (len(red_subject_raw), sha(red_subject_raw)) == (red_receipt['source_subject_ref']['bytes'], red_receipt['source_subject_ref']['sha256'])
red_subject = json.loads(red_subject_raw)
red_reference = red_subject['files_manifest']
red_raw = read(E / red_reference['path'])
assert (len(red_raw), sha(red_raw)) == (red_reference['bytes'], red_reference['sha256'])
red_source = read(Path(frame['red_source']))
expected_red = [dict(previous[path]) for path in sorted(previous)]
for row in expected_red:
    if row['path'] == 'crates/behavior-core/src/invocation/replay.rs':
        row.update(bytes=len(red_source), sha256=sha(red_source))
assert json.loads(red_raw) == expected_red
red_text = red_source.decode()
first = red_text.index('    #[cfg(feature = "validation-work")]\n    #[test]\n    fn prepared_replay_reuses_decoded_refusal()')
last = red_text.index('    #[test]\n    fn invocation_replay_decode_errors_are_typed()', first)
before_replay = next(row for row in frame['files'] if row['path'].endswith('/replay.rs'))
assert (red_text[:first] + red_text[last:]).encode() == read(Path(before_replay['before']['path']))
red_output = read(E / red / 'stdout.txt').decode()
assert 'left: 1' in red_output and 'right: 0' in red_output and '1 failed' in red_output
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
              compiled_applications=applications, public_surface_items=150, previous_native_quality='evidence/current-native-quality-018.json',
              native_input_changes_since_previous=changed, native_inputs_added_since_previous=added,
              source_frame_sha256=sha(read(E / 'prepared-replay-source067001.json')),
              derivation_controller_sha256=sha(read(Path(__file__))),
              scope='Complete current-source canonical suite for private prepared replay reuse, exact two-source delta, genuine repeated-decode red, six focused work/header/subject/comparison controls and32 captured replay/evidence controls. Failed canonical045 remains an incomplete WallLimit attempt. Local ownership reasoning does not establish full source/stdlib/compiler/heap refinement, P1-P8/Safety, product latency/lifecycle or independent release acceptance.',
              whole_product_complete=False)
path = guarded(E / 'current-native-quality-019.json')
if mode == 'write':
    assert not path.exists()
    path.write_text(json.dumps(result, indent=2) + '\n')
else:
    assert load(path) == result
print(json.dumps({key: result[key] for key in ['run', 'completed_gate_count', 'rust_test_pass_occurrences',
                                            'python_tests', 'native_input_files_rechecked', 'whole_product_complete']}))

