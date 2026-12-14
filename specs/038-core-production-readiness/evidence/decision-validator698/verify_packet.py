"""Verify the exact decision validator dispatch and original codec observations."""

import hashlib
import io
import json
import re
from pathlib import Path, PurePosixPath
import tarfile

ROOT = Path(__file__).resolve().parent
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}



def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def read_archive():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.decision-validator698.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage698.tar.xz.part{position:02d}"
        piece = (ROOT / row["name"]).read_bytes()
        assert 0 < len(piece) <= 90000 and binding(piece) == row["binding"]
        parts.append(piece)
    archive = b"".join(parts)
    assert binding(archive) == index["archive"] and len(archive) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as tar:
        for member in tar:
            path = PurePosixPath(member.name)
            assert not path.is_absolute() and ".." not in path.parts and not DENIED.intersection(path.parts)
            assert member.isfile() and member.name not in files and member.size <= 24 * 1024**2
            data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
            files[member.name] = data
    assert files.keys() == index["files"].keys()
    return files


PACKAGE = 'DirectDecisionVersion698'
OWNER = 'crates/behavior-core/src/record.rs'
TRIAL = 'f29b2aef96aa88f40a0e76a472aa783a2b8dc0c8'
BASE = 'd4c33ce4acdae864b88b206fbfcd9cd714a8578e'
PROOF_ROOTS = {
    'DecisionVersion.exactValidation', 'DecisionVersion.composedProfile',
    'DecisionVersion.archiveUsesOriginalValidator', 'DecisionVersion.currentUsesCurrentValidator',
    'DecisionVersion.missingOrNonTextVersionRejected', 'DecisionVersion.currentValidatorRefusalWinsOnReplay',
    'ActionReplayProfile.exactSelection', 'ActionReplayProfile.failedValidationWins',
    'ActionReplayProfile.commandArchiveRequiresCommandModule', 'ActionReplayProfile.legacyArchiveCannotCarryRefusalMarker',
}


def trial(files, load):
    prior = load('previous/remote-readback.json')
    assert prior['commit'] == 'fd781151e86367de12d0ea01c4336380aa9b22f3'
    subject = load('trial/subject.json')
    assert subject['baseline_tree'] == BASE and subject['tree'] == TRIAL
    delta = load('trial/validator-delta.json')
    assert delta['before'] == [subject['baseline_commit'], BASE] and delta['trial'] == [subject['commit'], TRIAL]
    assert delta['paths_compared'] == 1683 and delta['only_changed_path'] == OWNER
    assert delta['previous_blob'] == blob(files['previous/record.rs'])
    assert delta['trial_blob'] == blob(files['trial/source/' + OWNER])
    def replay_body(content):
        start = content.index(b'fn replay_profile(')
        stop = content.index(b'\nfn collect_read_keys(', start)
        return content[start:stop]

    replay = replay_body(files['previous/record.rs'])
    assert replay == replay_body(files['trial/source/' + OWNER])
    assert delta['unchanged_replay_body'] == binding(replay)
    patch = files['trial/validator-dispatch.patch']
    assert patch == (ROOT / 'validator-dispatch.patch').read_bytes() and binding(patch) == delta['patch']
    assert re.findall(rb'^\+\+\+ b/(.+)$', patch, re.M) == [OWNER.encode()]
    return subject


def extraction(files, load, subject):
    scope = load('capture/scope-with-format.json')
    compiler = load('capture/DecisionVersion698-receipt.json')
    result = load('capture/result-with-format.json')
    emitter = load(f'capture/{PACKAGE}-receipt.json')
    capture = files[f'capture/{PACKAGE}.llbc']
    assert scope['trial'] == result['trial'] == subject
    assert compiler['input_tree'] == subject['tree'] and compiler['exit'] == result['exit'] == emitter['exit'] == 0
    assert compiler['intermediate'] == result['ir'] == binding(capture)
    ir = json.loads(capture)
    assert not ir['has_errors']
    options = ir['translated']['options']
    assert options['start_from'] == scope['start_from'] == ['crate::record::replay_profile', 'crate::record::_::validate_decoded']
    assert options['opaque'] == scope['opaque'] == ['crate::record::validate_record07', 'crate::record::validate_record08']
    assert not any(options[name] for name in ('no_typecheck', 'no_normalize', 'skip_borrowck'))
    source = files['trial/source/' + OWNER]
    assert scope['exact_sources'][OWNER] == {'blob': blob(source), 'binding': binding(source)}
    [entry] = [row for row in ir['translated']['files'] if row and row['crate_name'] == 'behavior_core'
               and row['name'].get('Local') == OWNER]
    assert entry['contents'].encode() == source
    generated = files['capture/generated/Funs.lean']
    assert binding(generated) == result['products']['Funs.lean']
    assert generated == files[f'proof/project/{PACKAGE}/Funs.lean']
    mounted = load(f'proof/logs/{PACKAGE}-Funs.json')
    assert mounted['exit'] == 0 and mounted['source'] == binding(generated)
    failure = load('full-attempt/ActionValidators698-receipt.json')
    diagnostic = files['full-attempt/ActionValidators698.stderr']
    assert failure['input_tree'] == subject['tree'] and failure['exit'] != 0 and failure['stop'] is None
    assert failure['stderr'] == binding(diagnostic) and b'memory allocation' in diagnostic


def proofs(files, load):
    root = files['proof/project/DecisionVersion.lean']
    assert load('proof/logs/decision-version-proof-2.json')['source'] == binding(root)
    original = files['previous/ActionReplayProfile.lean']
    rebound = files['proof/project/ActionReplayProfile.lean']
    assert original.replace(b'DirectActionProfileEarly697', PACKAGE.encode()) == rebound
    assert load('proof/logs/rebound-action-profile.json')['source'] == binding(rebound)
    checks = files['proof/project/DecisionVersionChecks.lean'].decode()
    root_axioms = load('proof/proof-axioms.json')
    closure = set(load('proof/kernel-axioms.json')['closure'])
    assert PROOF_ROOTS == set(re.findall(r'^#check (\S+)$', checks, re.M)) == set(root_axioms)
    permitted = {'Classical.choice', 'Quot.sound', 'propext'}
    for name in ('TypesExternal', 'FunsExternal'):
        text = files[f'capture/generated/{name}_Template.lean'].decode()
        permitted |= set(re.findall(r'^axiom\s+([\w.]+)', text, re.M))
    assert set().union(*(set(row) for row in root_axioms.values())) <= closure <= permitted
    assert not ({'sorryAx', 'behavior_core.record.replay_profile', 'behavior_core.record.DecisionRecord.validate_decoded'} & closure)
    for check, code, marker in (
        ('decision-version-fresh-kernel', 0, 'Fresh default kernel accepted 10 roots'),
        ('decision-version-wrong-proof', 1, "declaration type mismatch, 'DecisionVersion.exactValidation'"),
        ('decision-version-archive-control', 1, 'validate07'),
    ):
        path = f'proof/logs/{check}'
        receipt = load(path + '.json')
        log = files[path + '.log']
        assert receipt['exit'] == code and receipt['log'] == binding(log) and marker.encode() in log
    before = b'if lib.equal text (toStr "0.7") then lib.validate07 doc'
    after = b'if lib.equal text (toStr "0.7") then lib.validate08 doc'
    assert root.count(before) == 1
    assert files['proof/project/DecisionVersionSwallowsArchive.lean'] == root.replace(before, after)


def native(files, load, subject):
    receipt = load('native/result.json')
    assert receipt['source'] == subject and receipt['build']['exit'] == 0
    assert (receipt['cases'], receipt['accepted'], receipt['refused']) == (53, 17, 36)
    assert receipt['pins'][1] == binding(files['trial/source/' + OWNER])
    assert receipt['pins'][2] == binding(files['trial/source/tests/fixtures/commands/records/receipt.json'])
    assert receipt['inputs'] == binding(files['native/cases.jsonl'])
    observations = files['native/trial.jsonl']
    assert observations == files['native/baseline.jsonl']
    for row in receipt['observations'].values():
        assert row['link']['exit'] == row['run']['exit'] == 0 and row['run']['log'] == binding(observations)
    assert load('previous/native-result.json')['library'] == receipt['observations']['baseline']['library']
    matrix = [json.loads(row) for row in files['native/cases.jsonl'].splitlines()]
    products = [json.loads(row) for row in observations.splitlines()]
    accepted = 0
    for case, row in zip(matrix, products, strict=True):
        assert row['case'] == case['case'] and row['parsed'] == row['typed']
        expected = case['expected']
        result = row['parsed']
        if 'intents' in expected:
            assert row['borrowed'] == {'valid': True} and 'error' not in result
            assert len(result['intents']) == expected['intents']
            assert json.loads(result['canonical']) == case['document']
            accepted += 1
        else:
            assert result == row['borrowed'] and result['error'] == 'INVALID_DECISION_RECORD'
            if 'message' in expected:
                assert result['message'] == expected['message']
            else:
                assert result['message'].startswith(expected['prefix'])
    assert accepted == 17 and len(products) == 53


if __name__ == '__main__':
    files = read_archive()
    load = lambda path: json.loads(files[path])
    subject = trial(files, load)
    extraction(files, load, subject)
    proofs(files, load)
    native(files, load, subject)
    print('Verified decision dispatch, ten fresh proof roots and 53 native products across three public input paths.')
