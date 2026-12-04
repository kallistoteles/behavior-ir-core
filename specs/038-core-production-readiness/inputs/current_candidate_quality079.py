"""Derive current Native quality from the complete gate and exact candidate source frame."""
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
from runner import read, guarded, guard_owned_path
from source_manifest import verify
from phase_profile_logic import require_closed
from endpoint_baseline import executable_digest
from supervisor_capture079 import verify_capture
from publication073 import git
from retention_io068 import sync_retained

sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))

def reference(path, ref):
    raw = read(path)
    assert (len(raw), sha(raw)) == (ref['bytes'], ref['sha256'])
    return raw

def closed(name, codes):
    receipt_raw = read(E / name / 'receipt.json')
    subject_raw = read(E / (name + '-subject.json'))
    after_raw = read(E / (name + '-source-after.json'))
    receipt, subject, after = map(json.loads, [receipt_raw, subject_raw, after_raw])
    require_closed(receipt, after, codes)
    assert receipt['source_subject_ref']['path'] == name + '-subject.json'
    assert receipt['source_subject_ref']['root_id'] == 'work'
    reference(E / (name + '-subject.json'), receipt['source_subject_ref'])
    assert after['manifest'] == {k: v for k, v in subject['files_manifest'].items() if k != 'root_id'}
    streams = [read(E / name / (stream + '.txt')) for stream in ['stdout', 'stderr']]
    assert [sha(raw) for raw in streams] == [receipt['stdout_sha256'], receipt['stderr_sha256']]
    return receipt, subject, streams, dict(receipt_sha256=sha(receipt_raw),
        subject_sha256=sha(subject_raw), source_after_sha256=sha(after_raw))

def main():
    mode = sys.argv[1]
    assert mode in ['write', 'check']
    assert not guarded(P / 'active-tree.json').exists()
    name = 'canonical-060'
    receipt, subject, streams, refs = closed(name, {0})
    stdout, stderr = [raw.decode() for raw in streams]
    assert subject['argv'] == [str(R / 'scripts/gates.sh')]
    assert subject['git_commit'] == '5cb79c3e04bd81b1d63f3d1eb583ba44ae764495'
    hooks = verify_capture(name, subject['supervisor_frame'])
    assert hooks['argv'] == [str(F / 'inputs/run_guarded_qa079b.py'),
        '--phase55', '--data-reserve3824', name, str(R / 'scripts/gates.sh')]
    current = verify(R, E, subject['files_manifest'])
    previous_quality = load(E / 'current-native-quality-021.json')
    previous = json.loads(reference(E / previous_quality['files_manifest']['path'],
        previous_quality['files_manifest']))
    old, new = [{row['path']: row for row in rows} for rows in [previous, current]]
    assert len(old) == len(new) == len(current) == 1631
    assert old.keys() == new.keys()
    changed = sorted(path for path in old if old[path] != new[path])
    assert changed == ['crates/behavior-verify/src/governance/trusted.rs',
        'crates/behavior-verify/tests/value_normalization.rs']
    frame_path = E / 'candidate079-source-final001.json'
    frame = load(frame_path)
    assert frame['baseline_native_manifest'] == previous_quality['files_manifest']
    assert frame['files_manifest'] == {k: v for k, v in subject['files_manifest'].items() if k != 'root_id'}
    source_rows = []
    before_sources = {}
    for i, path in enumerate(changed):
        before_path = P / f'candidate-source079001/{i}-before.rs'
        final_path = P / f'candidate-source079001/{i}-final.rs'
        before, final = read(before_path), read(final_path)
        assert before == git(['show', subject['git_commit'] + ':' + path])
        assert (len(before), sha(before)) == (old[path]['bytes'], old[path]['sha256'])
        assert final == read(R / path)
        assert (len(final), sha(final)) == (new[path]['bytes'], new[path]['sha256'])
        assert frame['files'][i] == dict(path=path, bytes=len(final),
            sha256=sha(final), private_path=str(final_path))
        before_sources[path] = before.decode()
        source_rows.append(dict(path=path,
            before=dict(path=str(before_path), bytes=len(before), sha256=sha(before)),
            after=dict(path=str(final_path), bytes=len(final), sha256=sha(final))))
    path = changed[0]
    before = before_sources[path]
    expected = before.replace('    content: Json,\n}\n#[derive(Debug, Clone)]\npub struct GovernanceCandidate',
        '    #[serde(rename = "content")]\n    _content: serde::de::IgnoredAny,\n}\n#[derive(Debug, Clone)]\npub struct GovernanceCandidate', 1)
    assert expected != before
    start = expected.index('        let body: CandidateBody = typed(&claim)?;')
    end = expected.index('    pub fn as_json(', start)
    body = expected[start:end]
    assert body.count('body.content') == 25
    header = '''        // Decode the same closed three-field envelope without materializing
        // its complete content again. All content validation and identity
        // checks below still run against the original immutable value.
        let body = CandidateBody::deserialize(&claim).map_err(|e| TrustedError {
            code: "INVALID_GOVERNANCE_DOCUMENT",
            message: e.to_string(),
        })?;
        // Serde accepts both maps and three-element sequences for this struct.
        // Keep both representations and their original public projections.
        let content = claim
            .get("content")
            .or_else(|| claim.as_array().and_then(|values| values.get(2)))
            .ok_or_else(|| TrustedError {
                code: "INVALID_GOVERNANCE_DOCUMENT",
                message: "candidate envelope has no content".into(),
            })?;'''
    body = body.replace('        let body: CandidateBody = typed(&claim)?;', header, 1)
    body = body.replace('body.content', 'content')
    assert body.count('content_hash(TAG_CANDIDATE_TRANSITION_V2, &content)?') == 1
    body = body.replace('content_hash(TAG_CANDIDATE_TRANSITION_V2, &content)?',
        'content_hash(TAG_CANDIDATE_TRANSITION_V2, content)?', 1)
    expected = expected[:start] + body + expected[end:]
    rustfmt = load(F / 'inputs/tools.json')['native']['rustfmt']
    rustfmt_path = guarded(guard_owned_path(Path(rustfmt['path'])).resolve())
    assert executable_digest(rustfmt_path) == rustfmt['sha256']
    formatted = subprocess.run([str(rustfmt_path), '--edition', '2024', '--emit', 'stdout'],
        input=expected.encode(), capture_output=True, timeout=15, check=True).stdout
    assert formatted == read(R / path)
    assert read(R / changed[1]).startswith(before_sources[changed[1]].encode())
    stages = re.findall(r'^gates: (.+)$', stderr, re.M)
    assert stages == ['cargo fmt', 'clippy', 'cargo test', 'prepared state work',
        'incremental validation work', 'cargo build', 'determinism check', 'boundary',
        'public surface', 'external consumer', 'workflows', 'terms', 'script tests', 'OK']
    groups = re.findall(r'test result: (\w+)\. (\d+) passed; (\d+) failed; (\d+) ignored', stdout)
    assert groups and all(g[0] == 'ok' and int(g[2]) == 0 for g in groups)
    assert sum(int(g[1]) for g in groups) == previous_quality['rust_test_pass_occurrences'] + 2
    assert len(groups) == previous_quality['test_result_groups']
    assert sum(int(g[3]) for g in groups) == previous_quality['preexisting_ignored_occurrences']
    python = [dict(tests=int(n), reported_seconds=float(s)) for n, s in
        re.findall(r'Ran (\d+) tests in ([0-9.]+)s', stderr)]
    assert [row['tests'] for row in python] == [11, 31]
    assert 'check-public-surface: OK (150 items)' in stdout
    qa = load(E / 'qa-configuration-075.json')
    assert subject['qa_configuration']['files'] == qa['configuration']
    for row in qa['configuration']:
        reference(R / row['path'], row)
    assert read(F / 'inputs/qa-record075.toml') == b'[profile.dev.package.behavior-core]\ncodegen-units = 17\n[profile.test.package.behavior-core]\ncodegen-units = 17\n'
    for row in qa['protected_library_before']:
        path = guarded(Path(row['path']))
        assert path.stat().st_size == row['bytes'] and executable_digest(path) == row['sha256']
    applications = []
    for path in [P / 'target/debug/behavior', P / 'target/consumer/debug/examples/durable_commands']:
        path = guarded(path)
        applications.append(dict(path=str(path), bytes=path.stat().st_size, sha256=executable_digest(path)))
    corpus = read(P / 'candidate-probe079002/corpus-candidate.stdout.txt')
    assert corpus == read(P / 'candidate-probe079002/corpus-baseline.stdout.txt')
    assert len(corpus.splitlines()) == 131
    probe_closures = []
    for run, codes, expected_manifest in [
        ('candidate079-baseline001', {1}, previous_quality['files_manifest']),
        ('candidate079-candidate002', {0}, subject['files_manifest'])]:
        rec, sub, _, ref = closed(run, codes)
        assert sub['files_manifest'] == expected_manifest
        probe_closures.append(dict(run=run, exit_code=rec['exit_code'], **ref))
    result = dict(format='core038.current-native-quality.v1', run=name,
        source_git_parent=subject['git_commit'], canonical_gate_passed=True, **refs,
        files_manifest=subject['files_manifest'], native_input_files_rechecked=len(current),
        stages=stages, completed_gate_count=13,
        rust_test_pass_occurrences=sum(int(g[1]) for g in groups), rust_test_failed_occurrences=0,
        preexisting_ignored_occurrences=sum(int(g[3]) for g in groups), test_result_groups=len(groups),
        python_tests=sum(row['tests'] for row in python), python_suites=python, public_surface_items=150,
        wall_ns=receipt['wall_ns'], profile_sha256=subject['profile_sha256'], argv=subject['argv'],
        compiled_applications=applications, qa_configuration=subject['qa_configuration'],
        protected_library_after=qa['protected_library_before'],
        previous_native_quality='evidence/current-native-quality-021.json',
        native_input_changes_since_previous=changed, native_inputs_added_since_previous=[],
        exact_source_rows=source_rows, exact_formatted_constructor_transformation_rederived=True,
        validation_content_borrow_substitutions=25, complete_corpus_rows=131, corpus_sha256=sha(corpus),
        classified_probe_closures=probe_closures, supervisor_frame=subject['supervisor_frame'],
        supervisor_source_files_rechecked=len(hooks['files']),
        derivation_controller_sha256=sha(read(Path(__file__))),
        scope='Complete final-source canonical suite for candidate envelope borrowing, with exact '
              'source transformation and selected original observation comparison. Canonical057/058 '
              'remain cache-limit failures and059 remains a supervisor failure. The131 cases and '
              'source frame are not general native/serde/compiler/heap or P1-P8/Safety proofs; '
              'no endpoint latency/lifecycle or independent release acceptance is established.',
        whole_product_complete=False)
    output = guarded(E / 'current-native-quality-022.json')
    if mode == 'write':
        with output.open('x') as stream:
            stream.write(json.dumps(result, indent=2) + '\n')
        sync_retained([output], [E])
    else:
        assert load(output) == result
    print(json.dumps({key: result[key] for key in ['run', 'completed_gate_count',
        'rust_test_pass_occurrences', 'test_result_groups', 'python_tests',
        'native_input_files_rechecked', 'whole_product_complete']}))

if __name__ == '__main__':
    main()

