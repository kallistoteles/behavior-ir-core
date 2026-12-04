"""Bind complete Native QA to the final borrowed replay source, preserving all failures."""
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


run = 'canonical-056'
receipt, subject, stdout, stderr, refs = closed(run, {0})
assert subject['argv'] == [str(R / 'scripts/gates.sh')]
current = verify(R, E, subject['files_manifest'])
previous_quality = load(E / 'current-native-quality-020.json')
previous_ref = previous_quality['files_manifest']
previous = json.loads(reference(E / previous_ref['path'], previous_ref))
old = {row['path']: row for row in previous}
new = {row['path']: row for row in current}
assert len(old) == len(previous) and len(new) == len(current) == 1631
assert old.keys() == new.keys()
changed = sorted(path for path in old if old[path] != new[path])
assert changed == [
    'crates/behavior-core/src/canonical.rs',
    'crates/behavior-core/src/invocation.rs',
    'crates/behavior-core/src/invocation/replay.rs',
    'crates/behavior-core/src/record.rs',
    'crates/behavior-store/src/store.rs']
frame_path = E / 'borrowed-replay-source-076.json'
frame = load(frame_path)
final_path = E / 'borrowed076-source-final001.json'
final_frame = load(final_path)
assert final_frame['files_manifest'] == subject['files_manifest']
assert final_frame['baseline_commit'] == frame['baseline_commit'] == '5809d079702e6dbd8d11cda5aa33d6df078b6828'
assert frame['baseline_native_manifest'] == previous_ref and frame['changed'] == changed
assert final_frame['previous_focused_green_manifest'] == frame['native_manifest']
assert final_frame['changed_since_focused_green'] == ['crates/behavior-core/src/record.rs']
before_sources = {}
source_rows = []
for row in frame['rows']:
    path = row['path']
    before = reference(Path(row['before']['path']), row['before'])
    assert (len(before), sha(before)) == (old[path]['bytes'], old[path]['sha256'])
    assert before == git(['show', frame['baseline_commit'] + ':' + path])
    before_sources[path] = before.decode()
    early = reference(Path(row['after']['path']), row['after'])
    final = read(R / path)
    assert (len(final), sha(final)) == (new[path]['bytes'], new[path]['sha256'])
    retained_final = P / 'borrowed-replay076001/0-final.rs' if path.endswith('/record.rs') else Path(row['after']['path'])
    assert read(retained_final) == final
    if not path.endswith('/record.rs'):
        assert early == final
    source_rows.append(dict(path=path, before=row['before'],
        after=dict(path=str(retained_final), bytes=len(final), sha256=sha(final))))

old_record = before_sources['crates/behavior-core/src/record.rs']
new_record = read(R / 'crates/behavior-core/src/record.rs').decode()
def replay_body(text, function):
    start = text.index('    let execution = replay_profile', text.index(function))
    return text[start:text.index('\nfn replay_profile', start)]
original_body = replay_body(old_record, 'fn reproduce_record(')
borrowed_body = replay_body(new_record, 'fn reproduce_decoded_record(')
expected_body = original_body
for before, after in [
    ('replay_profile(module, &stored)?', 'replay_profile(module, stored)?'),
    ('first_difference("", &stored, replayed.record().as_json())',
     'first_difference("", stored, replayed.record().as_json())')]:
    assert expected_body.count(before) == 1
    expected_body = expected_body.replace(before, after)
assert expected_body == borrowed_body
old_codec = before_sources['crates/behavior-core/src/canonical.rs']
new_codec = read(R / 'crates/behavior-core/src/canonical.rs').decode()
def predicate(text):
    return text[text.index('fn reusable_strict_value('):text.index('/// Decode a typed closed document')]
assert predicate(old_codec) == predicate(new_codec)
def common_validator(text):
    start = text.index('fn validate_common_record(')
    return text[start:text.index('\n}\n', start)+3]
assert common_validator(old_record) == common_validator(new_record)

red_receipt, red_subject, red_out, red_err, red_refs = closed('borrowed076-red002', {101})
expected_red = [dict(row) for row in previous]
red_paths = {
    'crates/behavior-core/src/record.rs': P / 'borrowed-replay076001/0-red.rs',
    'crates/behavior-core/src/invocation/replay.rs': P / 'borrowed-replay076001/1-red.rs'}
for row in expected_red:
    if row['path'] in red_paths:
        raw = read(red_paths[row['path']])
        row.update(bytes=len(raw), sha256=sha(raw))
assert json.loads(reference(E / red_subject['files_manifest']['path'], red_subject['files_manifest'])) == expected_red
assert 'left: 1' in red_err and 'right: 0' in red_err and '1 failed' in red_out
core_receipt, core_subject, core_out, core_err, core_refs = closed('borrowed076-core-green001', {0})
store_receipt, store_subject, store_out, store_err, store_refs = closed('borrowed076-store-work001', {0})
assert core_subject['files_manifest'] == store_subject['files_manifest'] == frame['native_manifest']
assert 'test result: ok. 47 passed; 0 failed' in core_out
assert 'test result: ok. 1 passed; 0 failed' in store_out
assert 'recovery_publication_reuses_exact_checked_invocation ... ok' in store_out

stages = re.findall(r'^gates: (.+)$', stderr, re.M)
assert stages == ['cargo fmt', 'clippy', 'cargo test', 'prepared state work', 'incremental validation work',
                  'cargo build', 'determinism check', 'boundary', 'public surface', 'external consumer',
                  'workflows', 'terms', 'script tests', 'OK']
groups = re.findall(r'test result: (\w+)\. (\d+) passed; (\d+) failed; (\d+) ignored', stdout)
assert groups and all(g[0] == 'ok' and int(g[2]) == 0 for g in groups)
assert 'test result: ok. 47 passed; 0 failed' in stdout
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
    protected_library_after=preserved, previous_native_quality='evidence/current-native-quality-020.json',
    native_input_changes_since_previous=changed, native_inputs_added_since_previous=[],
    initial_source_frame_sha256=sha(read(frame_path)), final_source_reference_sha256=sha(read(final_path)),
    exact_source_rows=source_rows, replay_body_identical_except_two_borrows=True,
    existing_codec_predicate_byte_identical=True, common_validator_body_byte_identical=True,
    genuine_decoder_red=dict(run='borrowed076-red002', exit_code=101, **red_refs),
    pre_final_scoped_core_green=dict(run='borrowed076-core-green001', passed=47, **core_refs),
    pre_final_scoped_store_green=dict(run='borrowed076-store-work001', passed=1, **store_refs),
    derivation_controller_sha256=sha(read(Path(__file__))),
    scope='Complete final-source canonical suite for five-file borrowed decision replay. '
          'Core-only codegen-units17 preserves historical library; semantic compiler flags and full gate unchanged. '
          'The replay body differs only by two borrow adjustments; the existing codec predicate and common validator are byte-identical. '
          'Scoped Core47/Store1 green runs precede the final record.rs Clippy/shared-result-helper correction and are explicitly pre-final. '
          'The setup failure borrowed076-red001 is not the genuine decoder red. Canonical053/054 retain Clippy/cache-stop failures;055 retains its incomplete WallLimit outcome after1855 passing occurrences. '
          'This does not establish full source/stdlib/compiler/heap refinement, P1-P8/Safety, product latency/lifecycle or independent release acceptance.',
    whole_product_complete=False)
output = guarded(E / 'current-native-quality-021.json')
if mode == 'write':
    with output.open('x') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')
else:
    assert load(output) == result
print(json.dumps({k: result[k] for k in ['run', 'completed_gate_count', 'rust_test_pass_occurrences',
    'test_result_groups', 'python_tests', 'native_input_files_rechecked', 'whole_product_complete']}))

