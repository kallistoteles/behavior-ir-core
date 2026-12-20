"""Verify the exact source binding and raw qualification products."""

from hashlib import sha1, sha256
import io
import json
from pathlib import Path
import re
import tarfile

FORMAT = 'core038.current-record-reasons731.v1'
DENIED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}

def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage731.tar.xz.part{slot:02d}"
        piece = (folder / item["name"]).read_bytes()
        assert 0 < len(piece) <= 90000 and binding(piece) == item["binding"]
        pieces.append(piece)
    archive = b"".join(pieces)
    assert binding(archive) == index["archive"] and len(archive) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as tar:
        for member in tar:
            path = Path(member.name)
            assert not path.is_absolute() and ".." not in path.parts and not DENIED.intersection(path.parts)
            assert member.isfile() and member.name not in files and member.size <= 16 * 1024**2
            files[member.name] = data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files

OWNER = 'crates/behavior-core/src/record.rs'

def git_blob(data):
    return sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()


def apply_one_file_patch(old, patch, old_blob, new_blob):
    headers = [f'diff --git a/{OWNER} b/{OWNER}', f'index {old_blob}..{new_blob} 100644',
               f'--- a/{OWNER}', f'+++ b/{OWNER}']
    lines = patch.splitlines(keepends=True)
    assert lines[:4] == [(line + '\n').encode() for line in headers]
    hunk = re.compile(rb'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@[^\n]*\n')
    old_lines = old.splitlines(keepends=True)
    written = []
    consumed = 0
    slot = 4
    while slot < len(lines):
        match = hunk.fullmatch(lines[slot])
        assert match
        begin, old_count, new_at, new_count = (int(value or b'1') for value in match.groups())
        assert consumed <= begin - 1
        written.extend(old_lines[consumed:begin - 1])
        consumed = begin - 1
        assert len(written) == new_at - 1
        slot += 1
        old_seen = new_seen = 0
        while slot < len(lines) and not lines[slot].startswith(b'@@'):
            sign, content = lines[slot][:1], lines[slot][1:]
            assert sign in (b' ', b'+', b'-')
            if sign in (b' ', b'-'):
                assert old_lines[consumed] == content
                consumed += 1
                old_seen += 1
            if sign in (b' ', b'+'):
                written.append(content)
                new_seen += 1
            slot += 1
        assert (old_seen, new_seen) == (old_count, new_count)
    written.extend(old_lines[consumed:])
    return b''.join(written)


def verify(folder):
    files = load_bytes(folder)

    def obj(name):
        return json.loads(files[name])

    baseline = obj('previous/subject.json')
    candidate = obj('clean-trial/subject.json')
    original_source = files['previous/source/record.rs']
    source = files['clean-trial/source/record.rs']
    assert baseline['tree'] == candidate['baseline_tree'] == '37a4a69a43f4a58d50d5dfad50d8203f19db4b3e'
    assert candidate['baseline_commit'] == baseline['commit']
    assert candidate['tree'] == '3f21098cb5e6ae2ca25cb1d9557665ccdf8bfb3b'
    assert candidate['base_files_verified'] == baseline['base_files_verified'] == 1683
    for subject, body in ((baseline, original_source), (candidate, source)):
        assert subject['source'] == {'path': OWNER, 'blob': git_blob(body), 'binding': binding(body)}
    raw_patch = files['clean-trial/trial.patch']
    assert source == apply_one_file_patch(original_source, raw_patch, git_blob(original_source), git_blob(source))
    review_patch = (folder / 'current-record-reasons.patch').read_bytes()
    assert review_patch == files['clean-trial/current-record-reasons.patch']
    assert review_patch == b''.join(b'\n' if line == b' \n' else line for line in raw_patch.splitlines(keepends=True))

    package = 'DirectCleanCurrentRecordReasons731'
    scope = obj('clean-capture/scope-with-format.json')
    exported = obj('clean-capture/result-with-format.json')
    compiler = obj('clean-capture/CleanCurrentRecordReasons731-receipt.json')
    extraction = obj('clean-capture/' + package + '-receipt.json')
    intermediate = files['clean-capture/' + package + '.llbc']
    assert scope['trial'] == exported['trial'] == candidate
    assert compiler['input_tree'] == candidate['tree']
    assert compiler['exit'] == extraction['exit'] == exported['exit'] == 0
    assert compiler['stop'] is None and extraction['stop'] is None
    assert compiler['intermediate'] == exported['ir'] == binding(intermediate)
    for channel in ('stdout', 'stderr'):
        assert extraction[channel] == binding(files[f'clean-capture/{package}.{channel}'])
    ir = json.loads(intermediate)
    flags = ir['translated']['options']
    assert not ir['has_errors'] and not any(flags[name] for name in ('no_typecheck', 'no_normalize', 'skip_borrowck'))
    assert all(flags[key] == scope[key] for key in ('start_from', 'opaque', 'include'))
    boundary = {'decode_record08', 'validate_common_record', 'validate_current_trace_fields'}
    assert set(flags['opaque']) == {'crate::record::' + name for name in boundary}
    [embedded] = [row['contents'].encode() for row in ir['translated']['files'] if row
                  and row['crate_name'] == 'behavior_core' and row['name'].get('Local') == OWNER]
    assert embedded == source
    for trial, extraction, name in (('reason-trial', 'reason-capture', 'CurrentRecordReasons731'),
                                    ('index-trial', 'index-capture', 'IndexedCurrentRecordReasons731')):
        attempt = obj(trial + '/subject.json')
        attempt_body = files[trial + '/source/record.rs']
        assert attempt['baseline_tree'] == baseline['tree'] and attempt['baseline_commit'] == baseline['commit']
        assert attempt_body == apply_one_file_patch(original_source, files[trial + '/trial.patch'],
                                                    git_blob(original_source), git_blob(attempt_body))
        raw = files[f'{extraction}/Direct{name}.llbc']
        receipt = obj(f'{extraction}/{name}-receipt.json')
        assert receipt['exit'] == 0 and receipt['input_tree'] == attempt['tree'] and receipt['intermediate'] == binding(raw)
        failed = obj(f'{extraction}/result-with-format.json')
        assert failed['trial'] == attempt and failed['exit'] == 2 and failed['products'] == {}
        run = obj(f'{extraction}/Direct{name}-receipt.json')
        log = files[f'{extraction}/Direct{name}.stdout']
        assert run['exit'] == 2 and run['stdout'] == binding(log) and b'Nested borrows are not supported' in log
    for leaf, pins in obj('proof/mount.json')['modules'].items():
        generated = leaf + ('_Template' if leaf.endswith('External') else '') + '.lean'
        assert pins['raw'] == exported['products'][generated] == binding(files['proof/generated/' + generated])
        assert pins['mounted'] == binding(files[f'proof/project/{package}/{leaf}.lean'])

    axioms = obj('proof/proof-and-shape-axioms.json')
    closure = set(obj('proof/kernel-and-shape-axioms.json')['closure'])
    assert len(axioms) == 20 and 'CurrentRecordReasons.exactValidation' in axioms
    assert set().union(*(set(row) for row in axioms.values())) <= closure
    assert {'record.' + name for name in boundary} <= closure
    assert not {'sorryAx', 'record.validate_current_header', 'record.current_archive_pair',
                'record.supported_current_record_profile', 'record.validate_current_reason_fields',
                'record.validate_reason_entries', 'record.validate_reason_entry_at'}.intersection(closure)
    for label, status, marker in (
        ('clean-rebound-CurrentRecordReasons', 0, None),
        ('current-record-reasons-fresh-kernel', 0, b'Fresh default kernel accepted 20 roots'),
        ('current-record-reasons-wrong-proof', 1, b'declaration type mismatch'),
        ('current-record-reasons-refusal-control', 1, b'unsolved goals'),
    ):
        log = files[f'proof/logs/{label}.log']
        receipt = obj(f'proof/logs/{label}.json')
        assert receipt['exit'] == status and receipt['log'] == binding(log)
        assert marker is None or marker in log
    assert obj('proof/logs/clean-rebound-CurrentRecordReasons.json')['source'] == binding(files['proof/project/CurrentRecordReasons.lean'])

    assert obj('previous/readback.json')['commit'] == '582920576e8de034b6409adc0ba8ee3a50031159'
    previous = obj('previous/native-result.json')
    native = obj('native/result.json')
    assert previous['source'] == baseline and native['source'] == candidate
    assert native['build']['exit'] == 0 and native['build']['log'] == binding(files['native/locked-release-build.log'])
    assert native['exact_source_bindings'][OWNER] == binding(source)
    result = files['native/baseline.jsonl']
    inputs = files['native/cases.jsonl']
    assert native['inputs'] == binding(inputs) and result == files['native/trial.jsonl']
    before, after = [native['observations'][role] for role in ('baseline', 'trial')]
    assert before['library'] == previous['observations']['trial']['library'] != after['library']
    for run in (before, after):
        assert run['link']['exit'] == run['run']['exit'] == 0 and run['run']['log'] == binding(result)
    cases = inputs.splitlines(keepends=True)
    rows = result.splitlines(keepends=True)
    count = previous['cases']
    assert binding(b''.join(cases[:count])) == previous['inputs']
    assert binding(b''.join(rows[:count])) == previous['observations']['trial']['run']['log']
    extra = obj('native/directed-baseline-result.json')
    assert extra['cases'] == len(cases[count:]) == len(rows[count:]) == 12
    for lines, kind, key in ((cases, 'inputs', 'inputs_sha256'), (rows, 'results', 'outputs_sha256')):
        data = b''.join(lines[count:])
        assert data == files[f'native/directed-baseline-{kind}.jsonl'] and sha256(data).hexdigest() == extra[key]
    for case, row in zip(map(json.loads, cases[count:]), map(json.loads, rows[count:]), strict=True):
        assert row['case'] == case['case']
        assert row['parsed'] == row['typed']
        if 'message' in case['expected']:
            assert row['parsed'] == row['borrowed'] == {
                'error': 'INVALID_DECISION_RECORD', 'message': case['expected']['message']}
        else:
            assert row['borrowed'] == {'valid': True} and len(row['parsed']['intents']) == case['expected']['intents']
    assert len(rows) == len(cases) == native['cases'] == 5498
    assert sum('error' not in json.loads(row)['parsed'] for row in rows) == native['accepted'] == 499
    assert len(rows) - native['accepted'] == native['refused'] == 4999
    tests = obj('native/existing-projection.json')
    assert tests['source'] == candidate and tests['run']['exit'] == 0 and tests['tests'] == 5
    assert tests['run']['log'] == binding(files['native/existing-projection.log'])
    assert b'5 passed' in files['native/existing-projection.log']
    earlier_lint = obj('prior-lint/clippy.json')
    earlier_source = files['entry-trial/source/record.rs']
    earlier_trial = obj('entry-trial/subject.json')
    assert earlier_lint['source'] == earlier_trial and earlier_lint['source'] != candidate
    assert earlier_lint['run']['exit'] == 101 and earlier_lint['run']['log'] == binding(files['prior-lint/clippy.log'])
    assert b'while-let-on-iterator' in files['prior-lint/clippy.log']
    assert earlier_source == apply_one_file_patch(original_source, files['entry-trial/trial.patch'],
                                                 git_blob(original_source), git_blob(earlier_source))
    before_projection = b'    let mut trace = trace.into_iter();\n    while let Some(step) = trace.next() {\n'
    assert earlier_source.count(before_projection) == 1
    assert source == earlier_source.replace(before_projection, b'    for step in trace {\n')
    lint = obj('native/clippy.json')
    assert lint['source'] == candidate and lint['run']['exit'] == 0
    assert lint['run']['log'] == binding(files['native/clippy.log'])
    print('Verified 20 fresh kernel roots, scoped Clippy and 5,498 byte-exact current-record outcomes.')


if __name__ == '__main__':
    verify(Path(__file__).resolve().parent)
