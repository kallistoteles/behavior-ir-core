"""Verify the exact source binding and raw qualification products."""

from hashlib import sha1, sha256
import io
import json
from pathlib import Path
import re
import tarfile

FORMAT = 'core038.current-decision-projection725.v1'
DENIED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}

def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage725.tar.xz.part{slot:02d}"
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
BASE_TREE = 'bb0ff02f88d4bd7cb4137e169c04a477fa6452d2'
PROJECTION_TREE = 'dfc686787ccea16ecbf22e3bd8ea468c90d64da9'
CAPTURES = (
    ('current-capture', 'CurrentDecision725', 'current-trial', b'Early returns inside of loops'),
    ('current-refined-capture', 'CurrentDecisionRefined725', 'current-refined-trial', b"FnOnce<(&'_0 serde_json"),
    ('current-direct-capture', 'CurrentDecisionDirect725', 'current-direct-trial', b'Joining region abstractions'),
    ('current-composition-capture', 'CurrentDecisionComposition725', 'current-direct-trial', b'retrieving the builtin information'),
    ('current-projection-capture', 'CurrentDecisionProjection725', 'current-projection-trial', b'Generated: /output/Funs.lean'),
)
OPAQUE_PHASES = ('decode_record08', 'validate_common_record', 'validate_current_header',
                 'validate_current_reason_fields', 'validate_current_trace_fields')
TRANSPARENT = ('validate_record08', 'project_current_trace', 'project_current_common',
               'complete_parent_universe', 'reject_null_fields', 'record_error')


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

    previous = obj('previous/subject.json')
    prior_source = files['previous/source/' + OWNER]
    assert previous['tree'] == BASE_TREE and previous['base_files_verified'] == 1683
    assert previous['source'] == {'path': OWNER, 'blob': git_blob(prior_source), 'binding': binding(prior_source)}
    assert obj('previous/readback.json')['commit'] == '129b33df1d45d36ecf932daea4113600cea135d9'
    assert obj('previous/trace-readback.json')['commit'] == 'bca53985345d98241fb227e0c68b0b898a0ee8ec'
    subjects = {}
    for trial in {trial for _, _, trial, _ in CAPTURES}:
        prefix = f'trials/{trial}/'
        subject = obj(prefix + 'subject.json')
        source = files[prefix + 'source/' + OWNER]
        parent, parent_source = (previous, prior_source) if trial != 'current-refined-trial' else (
            obj('trials/current-trial/subject.json'), files['trials/current-trial/source/' + OWNER])
        assert subject['baseline_tree'] == parent['tree'] and subject['baseline_commit'] == parent['commit']
        assert subject['base_files_verified'] == previous['base_files_verified']
        assert subject['source'] == {'path': OWNER, 'blob': git_blob(source), 'binding': binding(source)}
        assert apply_one_file_patch(parent_source, files[prefix + 'trial.patch'], git_blob(parent_source),
                                    git_blob(source)) == source
        subjects[trial] = (subject, source)
    candidate, candidate_source = subjects['current-projection-trial']
    assert candidate['tree'] == PROJECTION_TREE and candidate['commit'] == 'b73be685e00ef4456872f978330ccf710cecec6e'
    patch = files['trials/current-projection-trial/trial.patch']
    review_patch = (folder / 'current-record-projection.patch').read_bytes()
    assert review_patch == files['trials/current-record-projection.patch']
    assert review_patch == b''.join(b'\n' if line == b' \n' else line for line in patch.splitlines(keepends=True))

    for capture, label, trial, marker in CAPTURES:
        prefix = f'captures/{capture}/'
        direct_label = f'Direct{label}'
        subject, source = subjects[trial]
        receipt = obj(prefix + label + '-receipt.json')
        direct = obj(prefix + direct_label + '-receipt.json')
        scope = obj(prefix + 'scope-with-format.json')
        result = obj(prefix + 'result-with-format.json')
        raw = files[prefix + direct_label + '.llbc']
        assert scope['trial'] == result['trial'] == subject
        assert receipt['input_tree'] == subject['tree'] and receipt['exit'] == 0 and receipt['stop'] is None
        assert receipt['intermediate'] == result['ir'] == binding(raw)
        assert direct['exit'] == result['exit'] == (0 if capture == 'current-projection-capture' else 2)
        assert direct['stop'] is None
        streams = {channel: files[prefix + direct_label + '.' + channel] for channel in ('stdout', 'stderr')}
        assert all(direct[channel] == binding(stream) for channel, stream in streams.items())
        assert any(marker in stream for stream in streams.values())
        ir = json.loads(raw)
        options = ir['translated']['options']
        assert not ir['has_errors'] and not any(options[name] for name in ('no_typecheck', 'no_normalize', 'skip_borrowck'))
        assert all(options[key] == scope[key] for key in ('start_from', 'opaque', 'include'))
        extracted, = [row['contents'].encode() for row in ir['translated']['files'] if row
                      and row['crate_name'] == 'behavior_core' and row['name'].get('Local') == OWNER]
        assert extracted == source
        if capture == 'current-projection-capture':
            assert options['include'] == ['core::str::_::as_bytes']
            assert options['opaque'] == ['crate::record::' + name for name in OPAQUE_PHASES]
            for leaf, pins in obj('proof/mount.json')['modules'].items():
                generated = leaf + ('_Template' if leaf.endswith('External') else '') + '.lean'
                assert pins['raw'] == result['products'][generated] == binding(files['proof/generated/' + generated])
                assert pins['mounted'] == binding(files[f'proof/project/{direct_label}/{leaf}.lean'])

    proof_status = (
        ('current-projection-proof-8', 0, None, 'CurrentRecordProjection'),
        ('current-record-shapes-6', 0, None, 'CurrentRecordShapes'),
        ('current-record-and-shape-checks', 0, b'CurrentRecordShapes.exactNullRejection', 'CurrentRecordAndShapeChecks'),
        ('current-record-and-shape-fresh-kernel', 0, b'Fresh default kernel accepted 11 roots', None),
        ('current-record-and-shape-wrong-proof', 1, b'declaration type mismatch', None),
        ('current-record-and-shape-reorder-control', 1, b'unsolved goals', 'CurrentRecordAndShapeReordersChecks'),
        ('current-record-and-shape-null-control', 1, b'rfl', 'CurrentRecordTreatsNullAsAbsent'),
    )
    for check, expected, marker, module in proof_status:
        log = files[f'proof/logs/{check}.log']
        receipt = obj(f'proof/logs/{check}.json')
        assert receipt['exit'] == expected and receipt['log'] == binding(log)
        assert marker is None or marker in log
        if module is not None:
            assert receipt['source'] == binding(files[f'proof/project/{module}.lean'])
    axioms = obj('proof/proof-and-shape-axioms.json')
    expected_roots = {'CurrentRecordProjection.' + name for name in (
        'exactTrace', 'iterEmpty', 'iterHead', 'exactTraceLoop', 'exactCommands', 'exactProjection',
        'everyOccurrenceInOrder', 'exactDecision')}
    expected_roots.update('CurrentRecordShapes.' + name for name in ('exactParentUniverse', 'exactNullField', 'exactNullRejection'))
    assert set(axioms) == expected_roots
    closure = set(obj('proof/kernel-and-shape-axioms.json')['closure'])
    assert set().union(*(set(row) for row in axioms.values())) <= closure
    assert {'record.' + name for name in OPAQUE_PHASES} <= closure
    assert 'sorryAx' not in closure
    assert all(not re.search(r'(?:^|\.)record\.' + name + r'(?:$|\.|_loop)', item)
               for name in TRANSPARENT for item in closure)

    native = obj('native/result.json')
    assert native['source'] == candidate and native['build']['exit'] == 0
    assert native['build']['log'] == binding(files['native/locked-release-build.log'])
    assert native['exact_source_bindings'][OWNER] == binding(candidate_source)
    old_result = obj('previous/native-result.json')
    assert old_result['source'] == previous
    baseline = files['native/baseline.jsonl']
    assert baseline == files['native/trial.jsonl']
    before, after = (native['observations'][name] for name in ('baseline', 'trial'))
    assert before['library'] == old_result['observations']['trial']['library'] != after['library']
    for run in (before, after):
        assert run['link']['exit'] == run['run']['exit'] == 0 and run['run']['log'] == binding(baseline)
    matrix = files['native/cases.jsonl']
    input_rows = matrix.splitlines(keepends=True)
    output_rows = baseline.splitlines(keepends=True)
    assert native['inputs'] == binding(matrix)
    previous_trace = obj('previous/trace-native-result.json')
    assert previous_trace['cases'] == 5396
    assert previous_trace['inputs'] == binding(b''.join(input_rows[:5396]))
    assert previous_trace['observations']['baseline']['run']['log'] == binding(b''.join(output_rows[:5396]))
    directed = obj('native/directed/directed-baseline-result.json')
    assert directed['cases'] == 70
    for name, rows, key in (('inputs', input_rows, 'input_sha256'), ('results', output_rows, 'output_sha256')):
        new = b''.join(rows[5396:])
        assert new == files[f'native/directed/directed-baseline-{name}.jsonl']
        assert directed[key] == sha256(new).hexdigest()
    accepted = 0
    cases = set()
    admissions = 0
    for request, observed in zip(map(json.loads, input_rows), map(json.loads, output_rows), strict=True):
        assert observed['case'] == request['case'] and observed['case'] not in cases
        cases.add(observed['case'])
        outcome = observed['parsed']
        assert outcome == observed['typed']
        if 'identity' in request:
            assert observed['admitted_identity'] == request['identity']
            admissions += 1
        expected = request['expected']
        if 'intents' in expected:
            assert observed['borrowed'] == {'valid': True} and 'error' not in outcome
            assert len(outcome['intents']) == expected['intents']
            assert json.loads(outcome['canonical']) == request['document']
            assert outcome['intents'] == request['document'].get('commands', {'intents': []})['intents']
            accepted += 1
        else:
            assert observed['borrowed'] == outcome and outcome['error'] == 'INVALID_DECISION_RECORD'
            if 'message' in expected:
                assert outcome['message'] == expected['message']
            else:
                assert outcome['message'].startswith(expected['prefix'])
    assert len(cases) == native['cases'] == 5466
    assert accepted == native['accepted'] == 497 and len(cases) - accepted == native['refused'] == 4969
    assert admissions == native['admission_identities'] == 28
    tests = obj('native/existing-projection.json')
    assert tests['source'] == candidate and tests['run']['exit'] == 0 and tests['tests'] == 5
    assert tests['run']['log'] == binding(files['native/existing-projection.log'])
    assert b'5 passed' in files['native/existing-projection.log']
    print('Verified 11 fresh kernel roots, five bounded extractions, and 5,466 exact native outcomes.')


if __name__ == '__main__':
    verify(Path(__file__).resolve().parent)
