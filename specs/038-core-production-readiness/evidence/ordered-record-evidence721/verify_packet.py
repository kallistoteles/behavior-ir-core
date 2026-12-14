"""Verify the exact source binding and raw qualification products."""

from collections import Counter
from hashlib import sha1, sha256
import io
import json
from pathlib import Path
import re
import tarfile

FORMAT = 'core038.ordered-record-evidence721.v1'
DENIED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}

def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage721.tar.xz.part{slot:02d}"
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

PACKAGE = 'DirectExactRecordEvidence721'
OWNER = 'crates/behavior-core/src/record.rs'


def verify(folder):
    files = load_bytes(folder)

    def json_file(name):
        return json.loads(files[name])

    def git_blob(data):
        return sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()

    subject = json_file('trial/subject.json')
    old = files['previous/source/' + OWNER]
    new = files['trial/source/' + OWNER]
    assert subject['baseline_tree'] == '919aa091db78e3a2331f121c0ccd27f77c0e8010'
    assert subject['tree'] == 'bb0ff02f88d4bd7cb4137e169c04a477fa6452d2'
    assert subject['commit'] == '87c40bd5d0a6b099a341ae3ac856136a8390d677'
    assert subject['base_files_verified'] == 1683
    assert subject['source'] == {'path': OWNER, 'blob': git_blob(new), 'binding': binding(new)}
    patch = files['trial/trial.patch']
    assert (folder / 'ordered-record-evidence.patch').read_bytes() == b''.join(
        b'\n' if line == b' \n' else line for line in patch.splitlines(keepends=True))
    assert re.findall(rb'^diff --git a/(.+) b/\1$', patch, re.M) == [OWNER.encode()]
    assert f'index {git_blob(old)}..{git_blob(new)} 100644'.encode() in patch
    assert json_file('previous/remote-readback.json')['commit'] == '791e7f751c88d8f114930d6446355eaa296926ff'

    original = json_file('attempts/unchanged-record/result-with-format.json')
    assert original['exit'] == 1 and original['trial']['tree'] == subject['baseline_tree']
    assert b'Returns inside of nested loops are not supported yet' in files[
        'attempts/unchanged-record/DirectRecordEvidenceOriginal721.stdout']
    capture = json_file('capture/result-with-format.json')
    scope = json_file('capture/scope-with-format.json')
    intermediate = files[f'capture/{PACKAGE}.llbc']
    assert capture['trial'] == scope['trial'] == subject and capture['exit'] == 0
    assert capture['ir'] == binding(intermediate)
    ir = json.loads(intermediate)
    options = ir['translated']['options']
    assert ir['has_errors'] is False
    assert options['opaque'] == scope['opaque'] and options['start_from'] == scope['start_from']
    assert not any(options[name] for name in ('no_typecheck', 'no_normalize', 'skip_borrowck'))
    record_prefix = 'crate::record::'
    assert record_prefix + 'validate_record_evidence' not in options['opaque']
    assert {record_prefix + 'record_failure', record_prefix + 'trace_outcome'} <= set(options['opaque'])
    for name in (OWNER, 'crates/behavior-core/src/commands.rs', 'crates/behavior-core/src/admit/hash.rs',
                 'crates/behavior-core/src/facts.rs', 'crates/behavior-core/src/wire.rs'):
        embedded, = [row['contents'].encode() for row in ir['translated']['files'] if row
                     and row['crate_name'] == 'behavior_core' and row['name'].get('Local') == name]
        assert embedded == files['trial/source/' + name]
    mount = json_file('proof/mount.json')['modules']
    for module, pins in mount.items():
        name = module + ('_Template' if module.endswith('External') else '') + '.lean'
        assert binding(files['capture/generated/' + name]) == capture['products'][name] == pins['raw']
        assert binding(files[f'proof/project/{PACKAGE}/{module}.lean']) == pins['mounted']
    funs = files[f'proof/project/{PACKAGE}/Funs.lean']
    assert b'def record.validate_record_evidence\n  (document : record.Record07)' in funs
    for name in ('reasons', 'trace', 'derived', 'changes', 'lifecycle'):
        assert f'record.validate_record_{name} document.{name}'.encode() in funs

    roots = json_file('proof/proof-axioms.json')
    previous = json_file('previous/proof-axioms.json')
    extra = set(roots) - set(previous)
    assert len(roots) == 267 and len(previous) == 242 and len(extra) == 25
    assert previous.keys() <= roots.keys()
    assert 'CompleteArchivedEvidenceReplay.fullReplayChecksOrderedEvidence' in extra
    assert {'RecordEvidenceOrder.firstRefusal', 'DecisionEvidence.exactEvidence'} <= extra
    closure = set(json_file('proof/kernel-axioms.json')['closure'])
    assert set().union(*(set(row) for row in roots.values())) <= closure
    assert 'sorryAx' not in closure
    assert {'record.record_failure', 'record.trace_outcome', 'facts.Facts.from_json', 'core.result.Result.is_err',
            'exact.Rounding.parse', 'exact.Exact.parse', 'decimal.Dec.parse_str'} <= closure
    for name in ('validate_record_evidence', 'validate_record_reason', 'validate_record_reasons',
                 'validate_record_trace', 'validate_record_trace_step', 'validate_record_derived',
                 'validate_record_changes', 'validate_record_lifecycle'):
        assert 'record.' + name not in closure and 'behavior_core.record.' + name not in closure
    for check, expected, marker in (
            ('ordered-record-evidence-fresh-kernel', 0, b'Fresh default kernel accepted 267 roots'),
            ('ordered-record-evidence-wrong-proof', 1, b'declaration type mismatch'),
            ('ordered-record-evidence-first-refusal-control', 1, b'core.result.Result.Err')):
        log = files[f'proof/logs/{check}.log']
        receipt = json_file(f'proof/logs/{check}.json')
        assert receipt['exit'] == expected and receipt['log'] == binding(log) and marker in log

    public = json_file('native/result.json')
    suite = json_file('native/existing-suites.json')
    assert public['source'] == suite['source'] == subject and public['build']['exit'] == 0
    assert public['exact_source_bindings'][OWNER] == binding(new)
    data = files['native/cases.jsonl']
    assert public['inputs'] == binding(data)
    cases = [json.loads(line) for line in data.splitlines(keepends=True)]
    assert len(cases) == len({row['case'] for row in cases}) == public['cases'] == 5274
    prefix = b''.join(data.splitlines(keepends=True)[:5132])
    assert json_file('previous/native-result.json')['inputs'] == binding(prefix)
    focus = [row['case'].split('/')[1] for row in cases[5132:] if row['case'].startswith('evidence721/')]
    assert Counter(focus) == {'archive': 71, 'current': 71}
    baseline = files['native/baseline.jsonl']
    trial = files['native/trial.jsonl']
    assert baseline == trial
    old_run, new_run = (public['observations'][name] for name in ('baseline', 'trial'))
    assert old_run['library'] != new_run['library']
    for run in (old_run, new_run):
        assert run['link']['exit'] == run['run']['exit'] == 0 and run['run']['log'] == binding(trial)
    results = [json.loads(line) for line in trial.splitlines()]
    assert [row['case'] for row in cases] == [row['case'] for row in results]
    assert sum('error' not in row['parsed'] for row in results) == public['accepted'] == 471
    assert sum('error' in row['parsed'] for row in results) == public['refused'] == 4803
    assert suite['total'] == sum(suite['counts']) == 74
    print('Verified 267 kernel replay roots, 5,274 exact native comparisons and 74 tests.')


if __name__ == '__main__':
    verify(Path(__file__).resolve().parent)
