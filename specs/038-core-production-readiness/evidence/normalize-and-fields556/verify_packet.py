"""Verify exact paired workloads and accessor proof evidence."""

import hashlib
import io
import json
from pathlib import Path
from math import ceil
import tarfile

FORMAT = "core038.normalize-and-fields556.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage556.tar.xz.part{slot:02d}"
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
    resident = timing + 'resident/'
    subject = record(timing + 'subject.json')
    results = record(resident + 'results.json')
    profile = record(resident + 'profile.json')
    endpoints = record(resident + 'endpoints.json')['arms']
    admission = record(resident + 'admission.json')
    archive = record(timing + 'audit.json')
    release = record(resident + 'libraries.json')['candidate']
    threshold = record(resident + 'performance-contract.json')['statistics']['p95_limit_ns']
    assert archive['p95_limit_ns'] == threshold == 65_000_000
    assert archive['candidate'] == subject and archive['diagnostic_only']
    assert results['status'] == 'passed_scoped_exactness' and not profile['production_qualification']
    assert admission['profile'] == binding(files[resident + 'profile.json'])
    assert set(subject['changes']) == {'crates/behavior-store/src/muhash.rs', 'crates/behavior-store/src/store.rs'}
    assert subject['tree'] == endpoints['candidate']['tree'] == profile['runtime_tree'] == release['tree']
    assert subject['base_tree'] == endpoints['baseline']['tree'] == '4d83d67745aee32bc76a52f053634beb4f5ae5f1'
    assert endpoints['candidate']['endpoint']['sha256'] != endpoints['baseline']['endpoint']['sha256']
    assert endpoints == admission['endpoints']
    assert release['result']['exit'] == 0
    assert release['result']['log'] == binding(files[timing + 'receipts/locked-release-build.log'])
    tests = record(timing + 'receipts/normalization-tests.json')
    log = files[timing + 'receipts/normalization-tests.log']
    assert tests['exit'] == 0 and tests['log'] == binding(log)
    assert log.count(b'test result: ok.') == 5
    assert all(f'tests/{name}.rs'.encode() in log for name in ('commit', 'resulting_state_history', 'strict_profile_replay', 'lifecycle_create', 'muhash'))
    expected = record(resident + 'qualify191/expected/n256-h8.json')
    metrics = ('complete_ns', 'prepare_ns', 'commit_with_recovery_ns', 'delivery_ns')
    assert profile['schedule'] == [['n256-h8', role] for role in ('baseline', 'candidate', 'candidate', 'baseline')]
    assert len(archive['cells']) == len(results['trials']) == len(profile['schedule']) == 4
    boots = set()
    for index, (case, role) in enumerate(profile['schedule'], 1):
        name = f'{index:02}-{case}-{role}'
        trial = resident + f'trials/{name}/'
        cell = archive['cells'][index-1]
        summary = results['trials'][name]
        complete = record(trial + 'completed.json')
        boots.add(complete['boot'])
        assert complete['result'] == summary and complete['tree'] == endpoints[role]['tree']
        assert complete['endpoint'] == endpoints[role]['endpoint']
        for action in ('run', 'restart'):
            receipt = record(trial + f'{action}-receipt.json')
            assert receipt['exit'] == 0 and receipt['stop'] is None
            assert complete['endpoint']['path'] in receipt['argv']
        assert record(trial + 'products.json') == expected and len(expected) == summary['products'] == 692
        restarted = record(trial + 'work/case/restart-result.json')
        observed = record(trial + 'work/case/result.json')
        assert restarted['no_append'] and restarted['exact_original_response']
        assert observed['final_history'] == restarted['history'] and observed['full_original_eight_observations']
        assert observed['all_samples'][8:] == observed['samples'] and len(observed['samples']) == 128
        assert all(row['exact_reply_history_record_support'] and row['affected_entities'] == 1 for row in observed['all_samples'])
        assert summary['recoveries_without_append'] == 1 and summary['observations'] == 136
        assert cell['name'] == name and cell['role'] == role
        for metric in metrics:
            ordered = sorted(row[metric] for row in observed['samples'])
            assert {rank: ordered[ceil(int(rank[1:]) / 100 * len(ordered)) - 1]
                    for rank in ('p50', 'p95')} == cell['quantiles'][metric]
        assert cell['p95_met'] == (cell['quantiles']['complete_ns']['p95'] <= threshold)
    assert len(boots) == 1
    for position, (base, candidate) in enumerate(((0, 1), (3, 2))):
        cells = archive['cells']
        for metric in metrics:
            for rank in ('p50', 'p95'):
                assert archive['candidate_minus_baseline_ns'][position][metric][rank] == (
                    cells[candidate]['quantiles'][metric][rank] - cells[base]['quantiles'][metric][rank])
    for label, code, marker in (
        ('EnumFields-complete', 0, b''),
        ('EnumFieldsChecks-complete', 0, b"'EnumFields.exactRead' depends on axioms:"),
        ('enum-fields-fresh-replay', 0, b'Fresh default kernel accepted 6 roots'),
        ('enum-fields-fake-proof', 1, b"declaration type mismatch, 'EnumFields.exact'"),
        ('enum-read-mutation', 1, b'object.allowed ++ [key]'),
    ):
        prefix = 'fields/logs/' + label
        receipt = record(prefix + '.json')
        content = files[prefix + '.log']
        assert receipt['exit'] == code and receipt['log'] == binding(content) and marker in content
        if label == 'enum-fields-fresh-replay':
            actual = {line.removeprefix('Declared axiom in closure ') for line in content.decode().splitlines()
                      if line.startswith('Declared axiom in closure ')}
            assert actual == set().union(*map(set, record('fields/axioms.json').values()))
    print('Verified four exact native cohorts and six accessor proof roots with two rejection controls.')


if __name__ == '__main__':
    verify(Path(__file__).resolve().parent)
