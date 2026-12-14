"""Verify the exact action replay selector trial and its independent evidence."""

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
    assert index["format"] == "core038.action-replay-profile697.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage697.tar.xz.part{position:02d}"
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


PACKAGE = 'DirectActionProfileEarly697'
OWNER = 'crates/behavior-core/src/record.rs'
TRIAL = 'd4c33ce4acdae864b88b206fbfcd9cd714a8578e'
BASE = '6913f619654afcaf8783ce6852f19f547fb37020'
PROOF_ROOTS = {
    'ActionReplayProfile.exactSelection', 'ActionReplayProfile.failedValidationWins',
    'ActionReplayProfile.commandArchiveRequiresCommandModule', 'ActionReplayProfile.legacyArchiveCannotCarryRefusalMarker',
}


def trial(files, load):
    prior = load('previous/remote-readback.json')
    assert prior['commit'] == '651c032e54d3d675b93c6b2b9f8c7e99ec237215'
    subject = load('trial/subject.json')
    assert subject['baseline_tree'] == BASE and subject['tree'] == TRIAL
    delta = load('trial/action-delta.json')
    assert delta['before'] == [subject['baseline_commit'], BASE] and delta['trial'] == [subject['commit'], TRIAL]
    assert delta['paths_compared'] == 1683 and delta['only_changed_path'] == OWNER
    assert delta['previous_blob'] == blob(files['previous/record.rs'])
    assert delta['trial_blob'] == blob(files['trial/source/' + OWNER])
    patch = files['trial/action-profile.patch']
    assert patch == (ROOT / 'action-profile.patch').read_bytes() and binding(patch) == delta['patch']
    assert re.findall(rb'^\+\+\+ b/(.+)$', patch, re.M) == [OWNER.encode()]
    return subject


def extraction(files, load, subject):
    scope = load('capture/scope-with-format.json')
    compiler = load('capture/ActionProfileEarly697-receipt.json')
    result = load('capture/result-with-format.json')
    emitter = load(f'capture/{PACKAGE}-receipt.json')
    capture = files[f'capture/{PACKAGE}.llbc']
    assert scope['trial'] == result['trial'] == subject
    assert compiler['input_tree'] == subject['tree'] and compiler['exit'] == result['exit'] == emitter['exit'] == 0
    assert compiler['intermediate'] == result['ir'] == binding(capture)
    ir = json.loads(capture)
    assert not ir['has_errors']
    options = ir['translated']['options']
    assert options['start_from'] == scope['start_from'] == ['crate::record::replay_profile']
    assert options['opaque'] == scope['opaque'] == ['crate::record::_::validate_decoded', 'crate::record::validate_record07']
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
    assert load('first-attempt/result-with-format.json')['exit'] == 2
    assert b'InterpReduceCollapse.ml' in files['first-attempt/DirectActionProfile697.stdout']


def proofs(files, load):
    root = files['proof/project/ActionReplayProfile.lean']
    assert load('proof/logs/action-profile-proof-4.json')['source'] == binding(root)
    checks = files['proof/project/ActionReplayProfileChecks.lean'].decode()
    root_axioms = load('proof/proof-axioms.json')
    closure = set(load('proof/kernel-axioms.json')['closure'])
    assert PROOF_ROOTS == set(re.findall(r'^#check (\S+)$', checks, re.M)) == set(root_axioms)
    permitted = {'Classical.choice', 'Quot.sound', 'propext'}
    for name in ('TypesExternal', 'FunsExternal'):
        text = files[f'capture/generated/{name}_Template.lean'].decode()
        permitted |= set(re.findall(r'^axiom\s+([\w.]+)', text, re.M))
    assert set().union(*(set(row) for row in root_axioms.values())) <= closure <= permitted
    assert not ({'sorryAx', 'behavior_core.record.replay_profile'} & closure)
    for check, code, marker in (
        ('action-profile-fresh-kernel', 0, 'Fresh default kernel accepted 4 roots'),
        ('action-profile-wrong-proof', 1, "declaration type mismatch, 'ActionReplayProfile.exactSelection'"),
        ('action-profile-refusal-control', 1, 'conflicting historical record profile'),
    ):
        path = f'proof/logs/{check}'
        receipt = load(path + '.json')
        log = files[path + '.log']
        assert receipt['exit'] == code and receipt['log'] == binding(log) and marker.encode() in log
    before = b', toStr "refused_request"]\n  if reserved.any'
    assert root.count(before) == 1
    assert files['proof/project/ActionProfileAllowsRefusalMarker.lean'] == root.replace(before, b']\n  if reserved.any')


def native(files, load, subject):
    observed = load('native/result.json')
    assert observed['subject'] == subject and observed['cases'] == 16
    assert observed['build']['exit'] == observed['link']['exit'] == observed['run']['exit'] == 0
    archive = load('previous/action-archive-index.json')['files']
    assert observed['fixtures'] == archive['previous/native/fixtures.json']
    assert observed['baseline'] == archive['previous/native/measured.jsonl']
    raw = files['native/observed.jsonl']
    assert observed['run']['log'] == binding(raw) == archive['native/observed.jsonl']
    rows = [json.loads(row) for row in raw.splitlines()]
    assert len(rows) == len({row['case'] for row in rows}) == 16


if __name__ == '__main__':
    files = read_archive()
    load = lambda path: json.loads(files[path])
    subject = trial(files, load)
    extraction(files, load, subject)
    proofs(files, load)
    native(files, load, subject)
    print('Verified the exact action profile trial, four fresh proof roots and sixteen retained native products.')
