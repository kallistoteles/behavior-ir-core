"""Verify the recursive archive length route, replay proof and independent native observations."""

import hashlib
import io
import json
import re
from pathlib import Path
import tarfile

FORMAT = "core038.archive-length708.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage708.tar.xz.part{slot:02d}"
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



PACKAGE = 'DirectRetainedArchiveError708'
OWNER = 'crates/behavior-core/src/commands.rs'
TRIAL = 'e7dad7cd4706ded66271f3b1c77bf3a473b2ba3e'
BASE = '1a3c67ae3fd612c9101ca189c2d2c56d37476553'
NEW_ROOTS = {
    'ArchiveLengthRoute.exactCheck', 'ArchiveLengthRoute.exactDiagnostic',
    'ArchiveLengthRoute.successfulWireCheck', 'ArchiveLengthRoute.firstWireErrorSurvives',
    'ArchiveLengthRoute.archiveStopsAtLengthRefusal', 'ArchiveLengthRoute.replayChecksRecursiveLengths',
}
WIRE_PROOFS = ('WireLoopMonotonicity', 'NativeWireLengthBound', 'WireTraversalOrder', 'WireTraversalExact')


def git_blob(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()


def verify_source(folder, files):
    def data(name):
        return json.loads(files[name])

    scope = data('capture/scope-with-format.json')
    source = files['trial/source/' + OWNER]
    previous = files['previous/source/' + OWNER]
    delta = data('trial/length-delta.json')
    changed = delta['changes'][OWNER]
    assert set(delta['changes']) == {OWNER}
    assert [delta['before'][1], delta['trial'][1]] == [BASE, TRIAL]
    assert delta['paths_compared'] == 1683
    assert changed['trial_blob'] == git_blob(source) and changed['previous_blob'] == git_blob(previous)
    assert changed['trial'] == binding(source) and changed['previous'] == binding(previous)
    assert (folder / 'archive-length-route.patch').read_bytes() == files['trial/archive-length-route.patch']
    assert delta['patch'] == binding(files['trial/archive-length-route.patch'])
    assert scope['exact_sources'][OWNER] == {'blob': git_blob(source), 'binding': binding(source)}
    assert scope['trial']['tree'] == TRIAL
    result = data('capture/result-with-format.json')
    intermediate = files[f'capture/{PACKAGE}.llbc']
    assert result['exit'] == 0 and result['trial']['tree'] == TRIAL and result['ir'] == binding(intermediate)
    ir = json.loads(intermediate)
    assert not ir['has_errors']
    for path in ('record.rs', 'commands.rs', 'facts.rs', 'wire.rs'):
        key = 'crates/behavior-core/src/' + path
        [embedded] = [row['contents'].encode() for row in ir['translated']['files'] if row
                      and row['crate_name'] == 'behavior_core' and row['name'].get('Local') == key]
        assert embedded == files['trial/source/' + key]
    mount = data('proof/mount.json')
    for module, pins in mount['modules'].items():
        name = module + ('_Template' if module.endswith('External') else '') + '.lean'
        assert binding(files['capture/generated/' + name]) == pins['raw']
        assert result['products'][name] == pins['raw']
        assert binding(files[f'proof/project/{PACKAGE}/{module}.lean']) == pins['mounted']
    wire = files['trial/source/crates/behavior-core/src/wire.rs']
    assert delta['shared_wire']['wire_source'] == binding(wire)
    compare_wire_definitions(files, delta['shared_wire']['functions'])
    return binding(source)


def compare_wire_definitions(files, expected):
    def definition(program, name):
        pattern = r'^def\s+' + re.escape(name) + r'(?=\s|$)'
        [declaration] = list(re.finditer(pattern, program, re.M))
        return program[declaration.start():].split('\n/-- ', 1)[0].split('\nend', 1)[0].rstrip()

    old = files['precedent/generated/Funs.lean'].decode()
    new = files['capture/generated/Funs.lean'].decode()
    assert len(expected) == 7
    for name, pin in expected.items():
        before, after = definition(old, name), definition(new, name)
        assert before == after and binding(after.encode()) == pin


def numeric_lengths(value, path):
    if isinstance(value, str):
        yield (path, len(value.encode('utf-8')))
    elif isinstance(value, list):
        yield (path, len(value))
        for index, child in enumerate(value):
            yield from numeric_lengths(child, f'{path}[{index}]')
    elif isinstance(value, dict):
        yield (path, len(value))
        for key, child in sorted(value.items()):
            yield (path, len(key.encode('utf-8')))
            yield from numeric_lengths(child, f'{path}.{key}')


def verify_native_lengths(files):
    trial, before = 'length-native/trial/', 'length-native/before/'
    source = json.loads(files[trial + 'result.json'])
    prior = json.loads(files[before + 'result.json'])
    assert source['source']['tree'] == TRIAL and prior['source']['tree'] == BASE
    cases = files[trial + 'cases.jsonl']
    assert cases == files[before + 'cases.jsonl'] and source['inputs'] == prior['inputs'] == binding(cases)
    assert source['walker'] == prior['walker'] and source['walker'] == binding(files[trial + 'walker.rs'])
    assert files[trial + 'walker.rs'] == files[before + 'walker.rs']
    for name, ceiling in [('u32', 2**32 - 1), ('u8-control', 255)]:
        output = files[trial + name + '.jsonl']
        assert output == files[before + name + '.jsonl']
        assert source['results'][name]['run']['log'] == prior['results'][name]['run']['log'] == binding(output)
        refused = 0
        count = 0
        for line, observed_line in zip(cases.splitlines(), output.splitlines(), strict=True):
            fixture, observed = json.loads(line), json.loads(observed_line)
            assert fixture['case'] == observed['case']
            rejected = next((path for path, length in numeric_lengths(fixture['value'], 'commands')
                             if length > ceiling), None)
            if rejected is None:
                assert observed['observed'] == {'accepted': True}
            else:
                message = 'Structure { path: ' + json.dumps(rejected, ensure_ascii=False)
                message += ', message: "ENCODING_LIMIT: length exceeds u32" }'
                assert observed['observed'] == {'code': 'INVALID_COMMAND_ARCHIVE', 'message': message}
                refused += 1
            count += 1
        assert count == source['case_count'] == 328
        assert refused == (0 if name == 'u32' else 198)


def verify_native(files, source):
    result = json.loads(files['native/result.json'])
    prior = json.loads(files['previous/native-result.json'])
    assert result['source']['tree'] == TRIAL and result['source']['baseline_tree'] == BASE
    assert result['exact_source_bindings'][OWNER] == source and result['build']['exit'] == 0
    assert result['inputs'] == binding(files['native/cases.jsonl'])
    assert files['native/baseline.jsonl'] == files['native/trial.jsonl']
    assert result['observations']['baseline']['library'] == prior['observations']['trial']['library']
    assert result['observations']['trial']['library'] != result['observations']['baseline']['library']
    for name in ('baseline', 'trial'):
        assert result['observations'][name]['run']['log'] == binding(files[f'native/{name}.jsonl'])
    accepted = 0
    labels = set()
    for raw_case, raw_output in zip(files['native/cases.jsonl'].splitlines(),
                                    files['native/trial.jsonl'].splitlines(), strict=True):
        case, output = json.loads(raw_case), json.loads(raw_output)
        assert case['case'] == output['case'] and case['case'] not in labels
        labels.add(case['case'])
        answer = output['parsed']
        assert answer == output['typed']
        expected = case['expected']
        if 'intents' in expected:
            assert output['borrowed'] == {'valid': True}
            assert len(answer['intents']) == expected['intents']
            assert json.loads(answer['canonical']) == case['document'] and answer['state'] == case['document']['result']
            assert answer['intents'] == case['document']['commands']['intents']
            accepted += 1
        else:
            assert answer == output['borrowed'] and answer['error'] == 'INVALID_DECISION_RECORD'
            if 'message' in expected:
                assert answer['message'] == expected['message']
            else:
                assert answer['message'].startswith(expected['prefix'])
    assert len(labels) == result['cases'] == 750
    assert accepted == result['accepted'] == 111 and result['refused'] == 639


def verify_proofs(files):
    roots = json.loads(files['proof/proof-axioms.json'])
    closure = set(json.loads(files['proof/kernel-axioms.json'])['closure'])
    assert len(roots) == 62 and NEW_ROOTS <= roots.keys()
    assert set().union(*(set(row) for row in roots.values())) <= closure
    assert 'sorryAx' not in closure
    assert 'commands.check_archive_lengths' not in closure
    assert 'wire.checked_wire_lengths' not in closure
    assert 'commands.archive_wire_error_message' in closure
    assert 'commands.check_archive_canonical_order' not in closure
    assert 'commands.matches_intent_order_loop' not in closure
    assert 'commands.decode_archive' not in closure
    assert 'record.validate_common_body' not in closure
    assert 'record.validate_common_body_prefix' not in closure
    for name in ('DecisionVersion', 'ActionReplayProfile', 'ArchiveHeader', 'HashDigits', 'CanonicalHash', 'OrderedDecisionBody', 'OrderedCommandArchive', 'CanonicalIntentOrder'):
        before = files[f'previous/proof/{name}.lean'].replace(b'DirectArrayIntentOrder707', PACKAGE.encode())
        assert before == files[f'proof/project/{name}.lean']
    for name in WIRE_PROOFS:
        before = files[f'precedent/proof/{name}.lean'].replace(b'DirectWirePath544', PACKAGE.encode())
        assert before == files[f'proof/project/{name}.lean']
    checks = {'archive-length-final-fresh-kernel': (0, b'Fresh default kernel accepted 62 roots'),
              'archive-length-final-wrong-proof': (1, b'declaration type mismatch'),
              'archive-length-final-root-control': (1, b'wire.checked_wire_lengths raw')}
    for name, (exit_code, marker) in checks.items():
        log = files[f'proof/logs/{name}.log']
        receipt = json.loads(files[f'proof/logs/{name}.json'])
        assert receipt['exit'] == exit_code and receipt['log'] == binding(log) and marker in log


def verify_suites(files):
    status = json.loads(files['native/existing-suites.json'])
    log = files['native/existing-suites.log']
    assert status['source']['tree'] == TRIAL and status['run']['exit'] == 0
    assert status['run']['log'] == binding(log)
    lines = log.decode().splitlines()
    names = [Path(line.split()[1]).stem for line in lines if line.lstrip().startswith('Running tests/')]
    assert names == status['suites']
    counts = [int(line.split()[3]) for line in lines if line.startswith('test result: ok. ')]
    assert counts == status['counts'] and len(status['suites']) == len(counts) == 6
    assert all(counts) and sum(counts) == status['total']
    return status['total']


def main():
    folder = Path(__file__).resolve().parent
    files = load_bytes(folder)
    source = verify_source(folder, files)
    verify_native(files, source)
    verify_proofs(files)
    verify_native_lengths(files)
    total = verify_suites(files)
    print(f'Verified exact trial source, 750 independent native observations, {total} existing tests and 62 fresh kernel roots.')


if __name__ == '__main__':
    main()
