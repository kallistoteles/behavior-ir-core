"""Derive current Native QA from the closed full gate and exact decoder source frame."""
import hashlib
import json
from pathlib import Path
import re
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
from publication073 import git

sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))
mode = sys.argv[1]
assert mode in ['write', 'check']
assert not guarded(P / 'active-tree.json').exists()


def reference(path, ref):
    raw = read(guarded(path))
    assert (len(raw), sha(raw)) == (ref['bytes'], ref['sha256'])
    return raw


def closed(run, codes):
    receipt_raw = read(E / run / 'receipt.json')
    subject_raw = read(E / (run + '-subject.json'))
    after_raw = read(E / (run + '-source-after.json'))
    receipt, subject, after = map(json.loads, [receipt_raw, subject_raw, after_raw])
    require_closed(receipt, after, codes)
    assert subject_raw == reference(E / (run + '-subject.json'), receipt['source_subject_ref'])
    assert after['manifest'] == {k: v for k, v in subject['files_manifest'].items() if k != 'root_id'}
    stdout, stderr = [read(E / run / name) for name in ['stdout.txt', 'stderr.txt']]
    assert sha(stdout) == receipt['stdout_sha256'] and sha(stderr) == receipt['stderr_sha256']
    return receipt, subject, stdout.decode(), stderr.decode(), dict(
        receipt_sha256=sha(receipt_raw), subject_sha256=sha(subject_raw), source_after_sha256=sha(after_raw))


run = 'canonical-052'
receipt, subject, stdout, stderr, refs = closed(run, {0})
assert subject['argv'] == [str(R / 'scripts/gates.sh')]
current = verify(R, E, subject['files_manifest'])
previous_quality = load(E / 'current-native-quality-019.json')
previous_ref = previous_quality['files_manifest']
previous = json.loads(reference(E / previous_ref['path'], previous_ref))
old = {row['path']: row for row in previous}
new = {row['path']: row for row in current}
assert len(old) == len(previous) and len(new) == len(current) == 1631
assert old.keys() == new.keys()
changed = sorted(path for path in old if old[path] != new[path])
assert changed == ['crates/behavior-core/src/record.rs']
frame_path = E / 'current-record-projection-final-source-075.json'
frame = load(frame_path)
assert frame['native_source_manifest'] == subject['files_manifest']
assert frame['previous_native_quality'] == previous_ref and frame['changed'] == changed
before, red_source, final = [reference(Path(frame[k]['path']), frame[k]) for k in ['before', 'red', 'after']]
path = changed[0]
assert (len(before), sha(before)) == (old[path]['bytes'], old[path]['sha256'])
assert before == git(['show', '4917d55b450437ab7e0d99ee743eb690f2933f31:' + path])
assert final == read(R / path)
old_text, new_text = before.decode(), final.decode()
start = old_text.index('    if record.record_version', old_text.index('fn validate_record07'))
end = old_text.index('\n}\n', start)
new_start = new_text.index('    if record.record_version', new_text.index('fn validate_common_record'))
new_end = new_text.index('\n}\n', new_start)
assert old_text[start:end] == new_text[new_start:new_end]

red_receipt, red_subject, red_out, red_err, red_refs = closed('record075-projection-red001', {101})
red_manifest = red_subject['files_manifest']
expected_red = [dict(row) for row in previous]
for row in expected_red:
    if row['path'] == path:
        row.update(bytes=len(red_source), sha256=sha(red_source))
assert json.loads(reference(E / red_manifest['path'], red_manifest)) == expected_red
assert 'left: 1' in red_err and 'right: 0' in red_err and '1 failed' in red_out
green_receipt, green_subject, green_out, green_err, green_refs = closed('record075-core-all-green002', {0})
assert green_subject['files_manifest'] == subject['files_manifest']
assert 'test result: ok. 45 passed; 0 failed' in green_out

stages = re.findall(r'^gates: (.+)$', stderr, re.M)
assert stages == ['cargo fmt', 'clippy', 'cargo test', 'prepared state work', 'incremental validation work',
                  'cargo build', 'determinism check', 'boundary', 'public surface', 'external consumer',
                  'workflows', 'terms', 'script tests', 'OK']
groups = re.findall(r'test result: (\w+)\. (\d+) passed; (\d+) failed; (\d+) ignored', stdout)
assert groups and all(g[0] == 'ok' and int(g[2]) == 0 for g in groups)
python = [{'tests': int(n), 'reported_seconds': float(s)} for n, s in re.findall(r'Ran (\d+) tests in ([0-9.]+)s', stderr)]
assert [row['tests'] for row in python] == [11, 31]
assert 'check-public-surface: OK (150 items)' in stdout
qa = load(E / 'qa-configuration-075.json')
assert subject['qa_configuration']['files'] == qa['configuration']
for row in qa['configuration']:
    reference(R / row['path'], row)
assert read(F / 'inputs/qa-record075.toml') == b'[profile.dev.package.behavior-core]\ncodegen-units = 17\n[profile.test.package.behavior-core]\ncodegen-units = 17\n'
preserved = []
for row in qa['protected_library_before']:
    target = guarded(Path(row['path']))
    assert target.stat().st_size == row['bytes']
    assert executable_digest(target) == row['sha256']
    preserved.append(row)
applications = []
for target in [P / 'target/debug/behavior', P / 'target/consumer/debug/examples/durable_commands']:
    target = guarded(target)
    applications.append(dict(path=str(target), bytes=target.stat().st_size, sha256=executable_digest(target)))
result = dict(format='core038.current-native-quality.v1', run=run, source_git_parent=subject['git_commit'],
    canonical_gate_passed=True, **refs, files_manifest=subject['files_manifest'],
    native_input_files_rechecked=len(current), stages=stages, completed_gate_count=13,
    rust_test_pass_occurrences=sum(int(g[1]) for g in groups), rust_test_failed_occurrences=0,
    preexisting_ignored_occurrences=sum(int(g[3]) for g in groups), test_result_groups=len(groups),
    python_tests=sum(row['tests'] for row in python), python_suites=python, public_surface_items=150,
    wall_ns=receipt['wall_ns'], profile_sha256=subject['profile_sha256'], argv=subject['argv'],
    compiled_applications=applications, qa_configuration=subject['qa_configuration'],
    protected_library_after=preserved, previous_native_quality='evidence/current-native-quality-019.json',
    native_input_changes_since_previous=changed, native_inputs_added_since_previous=[],
    source_frame_sha256=sha(read(frame_path)), common_validator_body_byte_identical=True,
    genuine_decoder_red=dict(run='record075-projection-red001', exit_code=101, **red_refs),
    final_source_core_library_green=dict(run='record075-core-all-green002', passed=45, **green_refs),
    derivation_controller_sha256=sha(read(Path(__file__))),
    scope='Complete current-source canonical suite for the one-file typed record projection. '
          'Core-only codegen-units17 preserves historical library; semantic compiler flags and full gate unchanged. '
          'The common validator body is byte-identical; genuine redundant-decode red and final-source45-test green retained. '
          'Canonical047 through051 remain incomplete resource-stopped attempts. '
          'This does not establish full source/stdlib/compiler/heap refinement, P1-P8/Safety, product latency/lifecycle or independent release acceptance.',
    whole_product_complete=False)
output = guarded(E / 'current-native-quality-020.json')
if mode == 'write':
    with output.open('x') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')
else:
    assert load(output) == result
print(json.dumps({k: result[k] for k in ['run', 'completed_gate_count', 'rust_test_pass_occurrences',
    'test_result_groups', 'python_tests', 'native_input_files_rechecked', 'whole_product_complete']}))
