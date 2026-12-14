"""Verify the exact source binding and raw qualification products."""

from collections import Counter
from hashlib import sha1, sha256
import io
import json
from pathlib import Path
import re
import tarfile

FORMAT = 'core038.trace-outcome723.v1'
DENIED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}

def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage723.tar.xz.part{slot:02d}"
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
CAPTURES = (
    ('trace-evidence', 'TraceOutcomeEvidence723', (), b'SharedStrBytes105.prototype requires actual body'),
    ('trace-evidence-with-str', 'TraceOutcomeStringEvidence723', ('core::str',), b"FnOnce<(&'_0 serde_json"),
    ('trace-trial-capture', 'TraceOutcomeTrial723', ('core::str',), b'Joining region abstractions containing shared loans'),
    ('failure-evidence', 'FailureEvidence723', ('core::str::_::as_bytes',), b'Generated: /output/Funs.lean'),
)


def git_blob(data):
    return sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()


def verify(folder):
    files = load_bytes(folder)

    def json_file(name):
        return json.loads(files[name])

    previous = json_file('previous/evidence-final-trial/subject.json')
    trial = json_file('trial/subject.json')
    old_source = files['previous/source/' + OWNER]
    new_source = files['trial/source/' + OWNER]
    assert previous['tree'] == trial['baseline_tree'] == 'bb0ff02f88d4bd7cb4137e169c04a477fa6452d2'
    assert trial['tree'] == '5d6b298c3904437d0e8f304a880ee4eaacbd315a'
    assert previous['base_files_verified'] == trial['base_files_verified'] == 1683
    for subject, source in ((previous, old_source), (trial, new_source)):
        assert subject['source'] == {'path': OWNER, 'blob': git_blob(source), 'binding': binding(source)}
    patch = files['trial/trial.patch']
    assert files['trial/direct-trace-outcome.patch'] == (folder / 'direct-trace-outcome.patch').read_bytes()
    assert files['trial/direct-trace-outcome.patch'] == b''.join(
        b'\n' if line == b' \n' else line for line in patch.splitlines(keepends=True))
    assert re.findall(rb'^diff --git a/(.+) b/\1$', patch, re.M) == [OWNER.encode()]
    assert f'index {git_blob(old_source)}..{git_blob(new_source)} 100644'.encode() in patch
    assert json_file('previous/remote-readback.json')['commit'] == '129b33df1d45d36ecf932daea4113600cea135d9'

    for name, label, included, marker in CAPTURES:
        folder_name = f'captures/{name}/'
        receipt = json_file(folder_name + f'{label}-receipt.json')
        direct = json_file(folder_name + f'Direct{label}-receipt.json')
        scope = json_file(folder_name + 'scope-with-format.json')
        exported = json_file(folder_name + 'result-with-format.json')
        raw = files[folder_name + f'Direct{label}.llbc']
        subject = trial if name == 'trace-trial-capture' else previous
        assert scope['trial'] == exported['trial'] == subject
        assert receipt['input_tree'] == subject['tree'] and receipt['exit'] == 0 and receipt['stop'] is None
        assert receipt['intermediate'] == exported['ir'] == binding(raw)
        assert direct['exit'] == exported['exit'] == (0 if name == 'failure-evidence' else 2)
        assert direct['stop'] is None
        streams = {channel: files[folder_name + f'Direct{label}.{channel}'] for channel in ('stdout', 'stderr')}
        assert all(direct[channel] == binding(stream) for channel, stream in streams.items())
        assert any(marker in stream for stream in streams.values())
        ir = json.loads(raw)
        options = ir['translated']['options']
        assert not ir['has_errors'] and not any(options[name] for name in ('no_typecheck','no_normalize','skip_borrowck'))
        assert options['start_from'] == scope['start_from'] and options['opaque'] == scope['opaque']
        assert options['include'] == list(included)
        assert 'crate::record::record_failure' not in options['opaque']
        extracted, = [row['contents'].encode() for row in ir['translated']['files'] if row
                      and row['crate_name'] == 'behavior_core' and row['name'].get('Local') == OWNER]
        assert extracted == (new_source if subject == trial else old_source)
        if name == 'failure-evidence':
            assert options['start_from'] == ['crate::record::record_failure']
            for leaf, pins in json_file('proof/mount.json')['modules'].items():
                generated = leaf + ('_Template' if leaf.endswith('External') else '') + '.lean'
                assert pins['raw'] == exported['products'][generated] == binding(files['proof/generated/' + generated])
                assert pins['mounted'] == binding(files[f'proof/project/Direct{label}/{leaf}.lean'])

    axioms = json_file('proof/proof-axioms.json')
    closure = set(json_file('proof/kernel-axioms.json')['closure'])
    assert len(axioms) == 13 and 'SemanticFailureOrder.exactFailure' in axioms
    assert set().union(*(set(row) for row in axioms.values())) <= closure
    assert 'canonical.to_canonical_string' in closure
    assert not {'sorryAx', 'record.record_failure', 'behavior_core.record.record_failure', 'core.str.Str.as_bytes'}.intersection(closure)
    for check, expected, marker in (
            ('semantic-failure-fresh-kernel', 0, b'Fresh default kernel accepted 13 roots'),
            ('semantic-failure-wrong-proof', 1, b'declaration type mismatch'),
            ('semantic-failure-ignore-operand-control', 1, b'core.result.Result.Err')):
        log = files[f'proof/logs/{check}.log']
        receipt = json_file(f'proof/logs/{check}.json')
        assert receipt['exit'] == expected and receipt['log'] == binding(log) and marker in log

    public = json_file('native/result.json')
    assert public['source'] == trial and public['build']['exit'] == 0
    assert public['exact_source_bindings'][OWNER] == binding(new_source)
    data = files['native/cases.jsonl']
    assert public['inputs'] == binding(data)
    cases = data.splitlines(keepends=True)
    assert len(cases) == public['cases'] == 5396
    previous_native = json_file('previous/native-evidence/result.json')
    assert previous_native['source'] == previous
    assert previous_native['inputs'] == binding(b''.join(cases[:5274]))
    directed = files['native/directed-baseline-inputs.jsonl']
    assert b''.join(cases[5274:]) == directed
    assert Counter(json.loads(case)['case'].split('/')[1] for case in cases[5274:]) == {'archive': 61, 'current': 61}
    result = files['native/trial.jsonl']
    assert result == files['native/baseline.jsonl']
    assert b''.join(result.splitlines(keepends=True)[5274:]) == files['native/directed-baseline-results.jsonl']
    old_run, new_run = (public['observations'][name] for name in ('baseline', 'trial'))
    assert old_run['library'] == previous_native['observations']['trial']['library'] != new_run['library']
    for run in (old_run, new_run):
        assert run['link']['exit'] == run['run']['exit'] == 0 and run['run']['log'] == binding(result)
    rows = result.splitlines()
    assert len({json.loads(row)['case'] for row in rows}) == len(rows) == 5396
    assert sum('error' not in json.loads(row)['parsed'] for row in rows) == public['accepted'] == 489
    assert len(rows) - public['accepted'] == public['refused'] == 4907
    print('Verified 13 fresh kernel roots, four bounded extractions, and 5,396 exact native outcomes.')


if __name__ == '__main__':
    verify(Path(__file__).resolve().parent)
