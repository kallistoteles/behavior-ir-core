"""Verify the exact hash parser trial, replay composition and native byte oracle."""

import hashlib
import io
import json
import re
from math import ceil
from pathlib import Path
from statistics import median
import tarfile

FORMAT = "core038.canonical-hash704.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage704.tar.xz.part{slot:02d}"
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



PACKAGE = 'DirectHashLoop704'
PRIOR = 'DirectArchiveHeaderFormatted703'
OWNERS = ('crates/behavior-core/src/commands.rs', 'crates/behavior-core/src/record.rs')
TRIAL = '3749767742b70046922b7dfa1fd231291ecab1c7'
BASE = '5206fee7e935289d7e5d72d4496f02a772276336'
NEW_ROOTS = {'HashDigits.exactDigit', 'HashDigits.digitBound', 'CanonicalHash.exactError', 'CanonicalHash.exactLoop',
             'CanonicalHash.exactParse', 'CanonicalHash.exactRecordHash', 'CanonicalHash.replayUsesCanonicalHash'}


def git_blob(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()


def check_source(files, fetch):
    assert fetch('previous/remote-readback.json')['commit'] == '7db52d80774c90a849d3a409b6d7485e5a2274e4'
    trial = fetch('trial/subject.json')
    delta = fetch('trial/hash-delta.json')
    assert delta['before'][1] == trial['baseline_tree'] == BASE and delta['trial'] == [trial['commit'], TRIAL]
    assert trial['tree'] == TRIAL and delta['paths_compared'] == 1683
    assert set(delta['changes']) == set(OWNERS)
    patch = files['trial/canonical-hash.patch']
    assert patch == (Path(__file__).resolve().parent / 'canonical-hash.patch').read_bytes() and delta['patch'] == binding(patch)
    assert {name.decode() for name in re.findall(rb'^\+\+\+ b/(.+)$', patch, re.M)} == set(OWNERS)
    for name in OWNERS:
        previous = files['previous/source/' + name]
        current = files['trial/source/' + name]
        row = delta['changes'][name]
        assert row == {'previous': binding(previous), 'trial': binding(current),
                       'previous_blob': git_blob(previous), 'trial_blob': git_blob(current)}
    return trial


def extraction(files, fetch, trial):
    scope = fetch('capture/scope-with-format.json')
    result = fetch('capture/result-with-format.json')
    compiler = fetch('capture/HashLoop704-receipt.json')
    emitter = fetch(f'capture/{PACKAGE}-receipt.json')
    intermediate = files[f'capture/{PACKAGE}.llbc']
    assert scope['trial'] == result['trial'] == trial
    assert compiler['exit'] == emitter['exit'] == result['exit'] == 0
    assert compiler['input_tree'] == trial['tree'] and result['ir'] == compiler['intermediate'] == binding(intermediate)
    ir = json.loads(intermediate)
    options = ir['translated']['options']
    assert not ir['has_errors'] and not any(options[name] for name in ('no_typecheck', 'no_normalize', 'skip_borrowck'))
    assert options['start_from'] == scope['start_from'] == ['crate::record::replay_profile', 'crate::record::_::validate_decoded', 'crate::record::validate_record07']
    assert options['opaque'] == scope['opaque'] == ['crate::record::decode_record07', 'crate::record::validate_common_body', 'crate::record::validate_record08']
    for path in OWNERS:
        data = files['trial/source/' + path]
        assert scope['exact_sources'][path] == {'blob': git_blob(data), 'binding': binding(data)}
        [entry] = [row for row in ir['translated']['files'] if row and row['crate_name'] == 'behavior_core'
                   and row['name'].get('Local') == path]
        assert entry['contents'].encode() == data
    generated = files['capture/generated/Funs.lean']
    assert result['products']['Funs.lean'] == binding(generated)
    start = generated.index(b'def record.validate_common_header\n')
    stop = generated.index(b'/-- [behavior_core::record::validate_record07]:', start)
    core = generated[start:stop].replace(b'(record : record.Record07)', b'(document : record.Record07)')
    for field in (b'record_version', b'semantic_profile', b'behavior_version', b'action', b'result'):
        core = core.replace(b'record.' + field, b'document.' + field)
    for name in (b'validate_common_header', b'validate_common_body'):
        core = core.replace(b'record.' + name + b' record\n', b'record.' + name + b' document\n')
    needle = b'core.option.Option.is_none none'
    assert core.count(needle) == 1
    mounted = files[f'proof/project/{PACKAGE}/Funs.lean']
    assert mounted == generated[:start] + core.replace(needle, b'core.option.Option.is_none (none : Option String)') + generated[stop:]
    assert fetch(f'proof/logs/{PACKAGE}-Funs.json')['source'] == binding(mounted)
    assert fetch('first-attempt/result-with-format.json')['exit'] == 1
    assert b'Early returns inside of loops are not supported yet' in files['first-attempt/DirectCanonicalHash704.stdout']


def check_proofs(files, fetch):
    for owner in ('ActionReplayProfile', 'DecisionVersion', 'ArchiveHeader'):
        before = files[f'previous/proof/{owner}.lean']
        after = files[f'proof/project/{owner}.lean']
        assert before.replace(PRIOR.encode(), PACKAGE.encode()) == after
        assert fetch(f'proof/logs/hash-rebound-{owner}.json')['source'] == binding(after)
    for owner, log in (('CanonicalHash','canonical-hash-proof-5'), ('HashDigits','hash-digits-proof-3')):
        receipt = fetch(f'proof/logs/{log}.json')
        assert receipt['exit'] == 0 and receipt['source'] == binding(files[f'proof/project/{owner}.lean'])
    roots = fetch('proof/proof-axioms.json')
    listed = set(re.findall(r'^#check (\S+)$', files['proof/project/CanonicalHashChecks.lean'].decode(), re.M))
    assert len(roots) == 23 and set(roots) == listed and {name for name in roots if name.split('.')[0] in {'HashDigits','CanonicalHash'}} == NEW_ROOTS
    allowed = {'Classical.choice', 'Quot.sound', 'propext'}
    for template in ('TypesExternal', 'FunsExternal'):
        contents = files[f'capture/generated/{template}_Template.lean'].decode()
        allowed |= set(re.findall(r'^axiom\s+([\w.]+)', contents, re.M))
    closure = set(fetch('proof/kernel-axioms.json')['closure'])
    assert set().union(*(set(row) for row in roots.values())) <= closure <= allowed
    assert not ({'sorryAx', 'behavior_core.commands.parse_hash', 'behavior_core.commands.lowercase_hex_digit', 'behavior_core.record.record_hash'} & closure)
    for name, code, marker in (
        ('canonical-hash-fresh-kernel', 0, 'Fresh default kernel accepted 23 roots'),
        ('canonical-hash-wrong-proof', 1, "declaration type mismatch, 'HashDigits.exactDigit'"),
        ('canonical-hash-prefix-control', 1, 'runPairs'),
    ):
        path = 'proof/logs/' + name
        receipt = fetch(path + '.json')
        log = files[path + '.log']
        assert receipt['exit'] == code and receipt['log'] == binding(log) and marker.encode() in log
    proof = files['proof/project/CanonicalHash.lean']
    before = b'if bytes.val.length = 71 \xe2\x88\xa7 prefixBytes.val <+: bytes.val then'
    assert proof.count(before) == 1
    assert files['proof/project/HashWithoutPrefix.lean'] == proof.replace(before, b'if bytes.val.length = 71 then')


def check_native(files, fetch, trial):
    result = fetch('native/result.json')
    prior = fetch('previous/native-result.json')
    assert result['subject'] == trial and result['build']['exit'] == 0
    assert (result['cases'], result['accepted'], result['refused']) == (10101, 1443, 8658)
    assert result['inputs'] == binding(files['native/inputs.jsonl'])
    assert result['after']['tests/fixtures/commands/records/receipt.json'] == binding(files['trial/archive-receipt.json'])
    assert result['results']['baseline']['library'] == prior['observations']['trial']['library']
    observed = files['native/trial.jsonl']
    assert observed == files['native/baseline.jsonl']
    assert binding(observed) == fetch('native/first-native-result.json')['results']['trial']['run']['log']
    for role, parent, marker in (('baseline','previous',b'pub(crate) fn parse_hash('), ('trial','trial',b'fn identity_error() -> CommandError')):
        source = files[f'{parent}/source/' + OWNERS[0]]
        start = source.index(marker)
        stop = source.index(b'#[derive(serde::Deserialize)]\n', start)
        body = files[f'native/{role}-hash-body.rs']
        row = result['results'][role]
        assert source[start:stop] == body and row['body'] == binding(body)
        assert row['link']['exit'] == row['run']['exit'] == 0 and row['run']['log'] == binding(observed)
    native = (json.loads(row) for row in observed.splitlines())
    inputs = (json.loads(row) for row in files['native/inputs.jsonl'].splitlines())
    accepted = 0
    covered = 0
    for number, (text, outcome) in enumerate(zip(inputs, native, strict=True)):
        if re.fullmatch(r'sha256:[0-9a-f]{64}', text):
            decode = {'bytes': list(bytes.fromhex(text[7:]))}
            verdict = {'valid': True}
            accepted += 1
        else:
            decode = {'error': 'INVALID_COMMAND_ARCHIVE', 'message': 'expected a canonical sha256 identity'}
            verdict = {'error': 'INVALID_DECISION_RECORD', 'message': 'INVALID_COMMAND_ARCHIVE: expected a canonical sha256 identity'}
        assert outcome == {'case': number, 'decoder': decode, 'parsed': verdict, 'borrowed': verdict}
        covered += 1
    assert (covered, accepted) == (10101, 1443)


if __name__ == '__main__':
    files = load_bytes(Path(__file__).resolve().parent)
    fetch = lambda path: json.loads(files[path])
    subject = check_source(files, fetch)
    extraction(files, fetch, subject)
    check_proofs(files, fetch)
    check_native(files, fetch, subject)
    print('Verified exact canonical hash decoding, 23 fresh proof roots and 10,101 native cases.')
