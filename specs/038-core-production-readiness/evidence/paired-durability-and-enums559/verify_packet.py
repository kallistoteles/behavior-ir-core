"""Verify the paired durability trace and bounded enum proof evidence."""

import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import tarfile

FORMAT = "core038.paired-durability-and-enums559.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage559.tar.xz.part{slot:02d}"
        piece = (folder / item["name"]).read_bytes()
        assert 0 < len(piece) <= 45000 and binding(piece) == item["binding"]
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



def verify(folder):
    files = load_bytes(folder)

    def record(name):
        return json.loads(files[name])

    timing = 'timing/'
    comparison = 'comparison/'
    profile = record(timing + 'profile.json')
    results = record(timing + 'result.json')
    paired = record(comparison + 'audit.json')
    endpoints = record(comparison + 'resident/endpoints.json')['arms']
    assert results['comparison'] == binding(files[comparison + 'audit.json'])
    assert results['scope'] == profile and profile['configuration'] == [256, 8, 8, 128]
    assert not profile['primary_latency_qualification'] and not profile['protected_artifact_access']
    assert list(results['roles']) == profile['order'] == ['baseline', 'candidate']
    assert endpoints['baseline']['tree'] == paired['candidate']['base_tree'] == '4d83d67745aee32bc76a52f053634beb4f5ae5f1'
    assert endpoints['candidate']['tree'] == paired['candidate']['tree'] == 'e243df32177066585a9ec9e0e5d15edd9b4f2db5'
    assert results['host']['mount'][:3] == ['/data', 'ext4', '/dev/vdb']
    expected = record(comparison + 'resident/qualify191/expected/n256-h8.json')
    for role, run in results['roles'].items():
        assert run['endpoint'] == endpoints[role]['endpoint'] and run['tree'] == endpoints[role]['tree']
        root = timing + role + '/'
        assert record(root + 'products.json') == expected and len(expected) == 692
        native = record(root + 'work/case/result.json')
        assert native['samples'] == native['all_samples'][8:]
        assert all(row['exact_reply_history_record_support'] and row['affected_entities'] == 1 for row in native['all_samples'])
        assert len(native['all_samples']) == 136
        assert profile['strace'] in record(root + 'run-receipt.json')['argv']
        assert profile['strace'] not in record(root + 'restart-receipt.json')['argv']
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        for name, data in files.items():
            if name.startswith(timing):
                path = root / Path(name).relative_to(timing)
                if path.name != 'comparison.json':
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)
        subprocess.run([sys.executable, '-B', root / 'compare.py'], timeout=25, check=True, capture_output=True)
        assert (root / 'comparison.json').read_bytes() == files[timing + 'comparison.json']
    proof = 'bounded/'
    for label, code, marker in (
        ('BoundedFields-accessors', 0, b''),
        ('BoundedEnums-root-result', 0, b''),
        ('BoundedEnumsChecks', 0, b"'BoundedEnums.exact' depends on axioms:"),
        ('bounded-enums-fresh-replay', 0, b'Fresh default kernel accepted 4 roots'),
        ('bounded-enums-fake-proof', 1, b"declaration type mismatch, 'BoundedEnums.exact'"),
        ('enum-path-mutation', 1, b'other_values'),
    ):
        prefix = proof + 'logs/' + label
        receipt = record(prefix + '.json')
        content = files[prefix + '.log']
        assert receipt['exit'] == code and receipt['log'] == binding(content) and marker in content
        if label == 'bounded-enums-fresh-replay':
            actual = {line.removeprefix('Declared axiom in closure ') for line in content.decode().splitlines()
                      if line.startswith('Declared axiom in closure ')}
            assert actual == set().union(*map(set, record(proof + 'axioms.json').values()))
    extraction = 'combined-failure/'
    scope = record(extraction + 'scope.json')
    ir = record(extraction + 'ModuleWithEnums558-receipt.json')
    failure = record(extraction + 'result.json')
    assert failure['trial'] == scope['trial'] and failure['trial']['tree'] == ir['input_tree'] == 'd5700c0ecc138a5844cc7483d35c69566b473240'
    assert failure['ir'] == ir['intermediate'] and ir['exit'] == 0
    assert failure['exit'] == 2 and not failure['products']
    log = files[extraction + 'DirectModuleWithEnums558.stdout']
    assert b"Iterator', could not find the information for item 'any'" in log
    indexed = 'indexed-trial/'
    trial = record(indexed + 'subject.json')
    indexed_scope = record(indexed + 'scope.json')
    indexed_failure = record(indexed + 'result.json')
    indexed_ir = record(indexed + 'IndexedPublicEnums560-receipt.json')
    matched = record(indexed + 'native/native-result.json')
    assert trial == indexed_scope['trial'] == indexed_failure['trial'] == matched['subject']
    assert trial['base_tree'] == failure['trial']['tree'] and indexed_ir['input_tree'] == trial['tree']
    assert indexed_ir['exit'] == 0 and indexed_ir['intermediate'] == indexed_failure['ir']
    assert indexed_failure['exit'] == 2 and not indexed_failure['products']
    assert b"Iterator', could not find the information for item 'any'" in files[indexed + 'DirectIndexedPublicEnums560.stdout']
    assert matched['build']['exit'] == matched['graph_run']['exit'] == 0 and matched['graphs'] == 65536
    assert sum(case['cases'] for case in matched['matrices'].values()) == 1752
    print('Verified 2,176 barriers on exact products, four bounded enum proof roots, and the scoped emitter failure.')


if __name__ == '__main__':
    verify(Path(__file__).resolve().parent)
