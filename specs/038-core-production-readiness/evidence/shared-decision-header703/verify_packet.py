"""Verify the formatted decision header trial and composed proof receipts."""

import hashlib
import io
import json
import re
from math import ceil
from pathlib import Path
from statistics import median
import tarfile

FORMAT = "core038.shared-decision-header703.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage703.tar.xz.part{slot:02d}"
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



PACKAGE = 'DirectArchiveHeaderFormatted703'
PRIOR = 'DirectArchiveHeaderSplit700'
OWNER = 'crates/behavior-core/src/record.rs'
TRIAL = '5206fee7e935289d7e5d72d4496f02a772276336'
BASE = 'f29b2aef96aa88f40a0e76a472aa783a2b8dc0c8'
NEW_ROOTS = {
    'ArchiveHeader.exactKnown', 'ArchiveHeader.exactHeader', 'ArchiveHeader.exactCommon',
    'ArchiveHeader.exactArchive', 'ArchiveHeader.composedArchiveReplay', 'ArchiveHeader.bodyStopsOnHeaderRefusal',
}
REBOUND_ROOTS = {
    'DecisionVersion.exactValidation', 'DecisionVersion.composedProfile',
    'DecisionVersion.archiveUsesOriginalValidator', 'DecisionVersion.currentUsesCurrentValidator',
    'DecisionVersion.missingOrNonTextVersionRejected', 'DecisionVersion.currentValidatorRefusalWinsOnReplay',
    'ActionReplayProfile.exactSelection', 'ActionReplayProfile.failedValidationWins',
    'ActionReplayProfile.commandArchiveRequiresCommandModule', 'ActionReplayProfile.legacyArchiveCannotCarryRefusalMarker',
}


def git_blob(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()


def normalize(data, package):
    lines = data.replace(package.encode(), b'ArchiveHeaderExtraction').splitlines(keepends=True)
    return b''.join(line for line in lines if not line.lstrip().startswith(b'Source: '))


def compare_source(files, fetch):
    prior = fetch('previous/remote-readback.json')
    assert prior['commit'] == 'd00f4e4de246f4d9665075df4b74fba97a130e2d'
    trial = fetch('trial/subject.json')
    delta = fetch('trial/archive-delta.json')
    assert delta['before'][1] == BASE and delta['trial'] == [trial['commit'], TRIAL]
    assert trial['tree'] == TRIAL and delta['paths_compared'] == 1683 and delta['only_changed_path'] == OWNER
    assert delta['previous_blob'] == git_blob(files['previous/record.rs'])
    raw = files['trial/source/' + OWNER]
    assert delta['trial_blob'] == git_blob(raw)
    patch = files['trial/archive-header.patch']
    assert patch == (Path(__file__).resolve().parent / 'archive-header.patch').read_bytes() and delta['patch'] == binding(patch)
    assert re.findall(rb'^\+\+\+ b/(.+)$', patch, re.M) == [OWNER.encode()]
    before = b'fn validate_common_body(record: Record07) -> Result<crate::commands::CommandIntentBag, RecordError> {'
    after = b'fn validate_common_body(\n    record: Record07,\n) -> Result<crate::commands::CommandIntentBag, RecordError> {'
    old = files['previous/old-header-record.rs']
    assert old.count(before) == 1 and old.replace(before, after) == raw
    start = raw.index(b'fn replay_profile(')
    stop = raw.index(b'\nfn collect_read_keys(', start)
    assert delta['unchanged_replay_body'] == binding(raw[start:stop])
    return trial


def check_extraction(files, fetch, trial):
    source = fetch('capture/scope-with-format.json')
    compiler = fetch('capture/ArchiveHeaderFormatted703-receipt.json')
    emitter = fetch(f'capture/{PACKAGE}-receipt.json')
    result = fetch('capture/result-with-format.json')
    raw_ir = files[f'capture/{PACKAGE}.llbc']
    assert result['trial'] == source['trial'] == trial
    assert result['exit'] == compiler['exit'] == emitter['exit'] == 0
    assert compiler['input_tree'] == trial['tree'] and result['ir'] == compiler['intermediate'] == binding(raw_ir)
    ir = json.loads(raw_ir)
    assert not ir['has_errors']
    options = ir['translated']['options']
    assert options['start_from'] == source['start_from'] == ['crate::record::replay_profile', 'crate::record::_::validate_decoded', 'crate::record::validate_record07']
    assert options['opaque'] == source['opaque'] == ['crate::record::decode_record07', 'crate::record::validate_common_body',
                                                     'crate::record::record_hash', 'crate::record::validate_record08']
    assert not any(options[name] for name in ('no_typecheck', 'no_normalize', 'skip_borrowck'))
    record = files['trial/source/' + OWNER]
    assert source['exact_sources'][OWNER] == {'blob': git_blob(record), 'binding': binding(record)}
    [entry] = [row for row in ir['translated']['files'] if row and row['crate_name'] == 'behavior_core'
               and row['name'].get('Local') == OWNER]
    assert entry['contents'].encode() == record
    rebound = fetch('trial/formatted-binding.json')
    assert rebound['formatted'] == trial and rebound['prior']['tree'] == trial['baseline_tree']
    for module, row in rebound['entries'].items():
        name = module + ('_Template' if module.endswith('External') else '') + '.lean'
        raw = files['capture/generated/' + name]
        baseline = files['previous/generated/' + name]
        assert row['previous'] == binding(baseline) and row['formatted'] == binding(raw) == result['products'][name]
        assert normalize(raw, PACKAGE) == normalize(baseline, PRIOR)
        assert row['normalized'] == binding(normalize(raw, PACKAGE))
        assert row['compiled_formatted'] == binding(files[f'proof/project/{PACKAGE}/{module}.lean'])
    assert set(rebound['entries']) == {'TypesExternal', 'Types', 'FunsExternal', 'Funs'}
    data = files['capture/generated/Funs.lean']
    start = data.index(b'def record.validate_common_header\n')
    stop = data.index(b'/-- [behavior_core::record::validate_record07]:', start)
    core = data[start:stop].replace(b'(record : record.Record07)', b'(document : record.Record07)')
    for field in (b'record_version', b'semantic_profile', b'behavior_version', b'action', b'result'):
        core = core.replace(b'record.' + field, b'document.' + field)
    for name in (b'validate_common_header', b'validate_common_body'):
        core = core.replace(b'record.' + name + b' record\n', b'record.' + name + b' document\n')
    assert core.count(b'core.option.Option.is_none none') == 1
    core = core.replace(b'core.option.Option.is_none none', b'core.option.Option.is_none (none : Option String)')
    mounted = files[f'proof/project/{PACKAGE}/Funs.lean']
    assert mounted == data[:start] + core + data[stop:]
    compiled = fetch(f'proof/logs/{PACKAGE}-Funs.json')
    assert compiled['exit'] == 0 and compiled['source'] == binding(mounted)


def check_proofs(files, fetch):
    for name in ('ActionReplayProfile', 'DecisionVersion', 'ArchiveHeader'):
        original = files[f'previous/proof/{name}.lean']
        rebound = files[f'proof/project/{name}.lean']
        assert original.replace(PRIOR.encode(), PACKAGE.encode()) == rebound
        receipt = fetch(f'proof/logs/archive-header-formatted-{name}.json')
        assert receipt['exit'] == 0 and receipt['source'] == binding(rebound)
    roots = fetch('proof/proof-axioms.json')
    listed = set(re.findall(r'^#check (\S+)$', files['proof/project/ArchiveHeaderChecks.lean'].decode(), re.M))
    assert NEW_ROOTS | REBOUND_ROOTS == set(roots) == listed and len(roots) == 16
    allowed = {'Classical.choice', 'Quot.sound', 'propext'}
    for template in ('TypesExternal', 'FunsExternal'):
        contents = files[f'capture/generated/{template}_Template.lean'].decode()
        allowed |= set(re.findall(r'^axiom\s+([\w.]+)', contents, re.M))
    closure = set(fetch('proof/kernel-axioms.json')['closure'])
    assert set().union(*(set(row) for row in roots.values())) <= closure <= allowed
    assert not ({'sorryAx', 'behavior_core.record.validate_common_header', 'behavior_core.record.validate_record07'} & closure)
    for name, code, marker in (
        ('archive-header-fresh-kernel', 0, 'Fresh default kernel accepted 16 roots'),
        ('archive-header-wrong-proof', 1, "declaration type mismatch, 'ArchiveHeader.exactKnown'"),
        ('archive-header-refusal-control', 1, 'unsolved goals'),
    ):
        path = 'proof/logs/' + name
        receipt = fetch(path + '.json')
        log = files[path + '.log']
        assert receipt['exit'] == code and receipt['log'] == binding(log) and marker.encode() in log
    source = files['proof/project/ArchiveHeader.lean']
    before = b'  match header lib document with\n  | .Err error => .Err error\n  | .Ok _ => lib.body document'
    assert source.count(before) == 1
    assert files['proof/project/ArchiveHeaderBypassesRefusal.lean'] == source.replace(before, b'  lib.body document')


def check_native(files, fetch, subject):
    prior = fetch('previous/native-result.json')
    receipt = fetch('native/result.json')
    assert prior['source']['tree'] == subject['baseline_tree']
    assert receipt['source'] == subject and receipt['build']['exit'] == 0
    assert receipt['pins'][1] == binding(files['trial/source/' + OWNER])
    assert (receipt['cases'], receipt['accepted'], receipt['refused']) == (87, 35, 52)
    assert receipt['inputs'] == binding(files['native/cases.jsonl'])
    observed = files['native/baseline.jsonl']
    assert observed == files['native/trial.jsonl']
    assert binding(observed) == prior['observations']['trial']['run']['log']
    for name, row in receipt['observations'].items():
        assert row['link']['exit'] == row['run']['exit'] == 0 and row['run']['log'] == binding(observed)
        if name == 'baseline':
            assert row['library'] == prior['observations']['trial']['library']
    inputs = [json.loads(row) for row in files['native/cases.jsonl'].splitlines()]
    rows = [json.loads(row) for row in observed.splitlines()]
    positive = 0
    for case, row in zip(inputs, rows, strict=True):
        assert row['case'] == case['case'] and row['parsed'] == row['typed']
        expected = case['expected']
        actual = row['parsed']
        if 'intents' in expected:
            assert row['borrowed'] == {'valid': True} and 'error' not in actual
            assert len(actual['intents']) == expected['intents'] and json.loads(actual['canonical']) == case['document']
            positive += 1
        else:
            assert actual == row['borrowed'] and actual['error'] == 'INVALID_DECISION_RECORD'
            if 'message' in expected:
                assert actual['message'] == expected['message']
            else:
                assert actual['message'].startswith(expected['prefix'])
    assert positive == 35 and len(rows) == 87


if __name__ == '__main__':
    files = load_bytes(Path(__file__).resolve().parent)
    fetch = lambda path: json.loads(files[path])
    subject = compare_source(files, fetch)
    check_extraction(files, fetch, subject)
    check_proofs(files, fetch)
    check_native(files, fetch, subject)
    print('Verified the formatted archive header trial, 16 fresh proof roots and 87 exact native outcomes.')
