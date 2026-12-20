"""Verify the exact source binding and raw qualification products."""

from hashlib import sha256
import io
import json
from math import ceil
from pathlib import Path
import tarfile

FORMAT = 'core038.release-candidate-reproduction.v1'
DENIED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}

def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"candidate.tar.xz.part{slot:02d}"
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

SOURCE = {
    'commit': '42003d56d72d38ef83177634b52a956372626cd4',
    'tree': '919aa091db78e3a2331f121c0ccd27f77c0e8010',
}
LIMIT_NS = 65_000_000
FROZEN = ('smoke', 'n2-h8', 'n256-h8', 'n2-h128', 'n256-h128', 'n256-h8')
PAIR = (
    ('n256-h8', 'baseline'), ('n256-h8', 'alternate'),
    ('n256-h8', 'alternate'), ('n256-h8', 'baseline'),
    ('n256-h128', 'alternate'), ('n256-h128', 'baseline'),
    ('n256-h128', 'baseline'), ('n256-h128', 'alternate'),
)


def percentile(values, rank):
    return sorted(values)[ceil(len(values) * rank / 100) - 1]


def campaign(files, location, schedule, placement, expected_endpoint):
    def data(name):
        return files[f'{location}/{name}']

    def obj(name):
        return json.loads(data(name))

    profile = obj('profile.json')
    assert tuple(map(tuple, profile['schedule'])) == schedule
    admission = obj('admission.json')
    assert admission['profile'] == binding(data('profile.json'))
    assert admission['controller'] == binding(data('measure.py'))
    assert admission['mount'][:3] == profile['mount'] == ['/data', 'ext4', '/dev/vdb']
    assert profile['runtime_tree'] == SOURCE['tree'] and profile['candidate'] == SOURCE['commit']
    assert profile['targets_ns'] == {'p95': LIMIT_NS}
    rules = obj('performance-contract.json')['statistics']
    assert rules['p95_limit_ns'] == LIMIT_NS and rules['acceptance_metric'] == 'p95'
    expected_controller_cpus = [6, 7]
    if len(placement) == 1:
        assert profile['worker_cpu'] == placement['candidate']
        assert admission['affinity'] == [profile['worker_cpu']]
        assert admission['controller_affinity'] == profile['controller_cpus'] == expected_controller_cpus
    else:
        assert admission['cpu_placements'] == profile['cpu_placements'] == placement
        assert admission['controller_cpus'] == profile['controller_cpus'] == expected_controller_cpus
    assert set(placement.values()).isdisjoint(expected_controller_cpus)
    arms = obj('endpoints.json')['arms']
    assert arms == admission['endpoints'] and set(arms) == set(placement)
    for arm in arms.values():
        assert arm == expected_endpoint
    freeze = obj('qualify191/freeze.json')['cells']
    result = obj('results.json')
    assert result['status'] == 'passed_scoped_exactness' and 'failure' not in result
    assert 0 < result['elapsed_seconds'] <= profile['campaign_wall_seconds']
    assert set(result['trials']) == {f'{i:02}-{cell}-{role}' for i, (cell, role) in enumerate(schedule, 1)}
    rows = []
    for index, (cell, role) in enumerate(schedule, 1):
        name = f'{index:02}-{cell}-{role}'
        prefix = f'trials/{name}/'
        terminal = obj(prefix + 'completed.json')
        assert terminal['name'] == name and terminal['tree'] == SOURCE['tree']
        assert terminal['endpoint'] == expected_endpoint['endpoint']
        if 'cpu' in terminal:
            assert terminal['cpu'] == placement[role]
        else:
            assert admission['affinity'] == [placement[role]]
        assert terminal['result'] == result['trials'][name]
        cfg = freeze[cell]['config']
        expected = data(f'qualify191/expected/{cell}.json')
        assert admission['inputs'][cell] == {'configuration': cfg, 'original_products': binding(expected)}
        assert binding(expected) == freeze[cell]['manifest']
        products = obj(prefix + 'products.json')
        assert products == json.loads(expected) and terminal['result']['products'] == len(products)
        content = prefix + 'work/case/'
        endpoint = obj(content + 'result.json')
        restart = obj(content + 'restart-result.json')
        restart_contract = obj(content + 'restart-contract.json')
        assert restart['no_append'] and restart['exact_original_response']
        assert restart['history'] == restart_contract['head'] == endpoint['final_history']
        assert restart['response_sha256'] == restart_contract['response_sha256'] == products['responses/restarted.json']['sha256']
        for verb in ('run', 'restart'):
            received = obj(prefix + verb + '-receipt.json')
            assert received['exit'] == 0 and received['stop'] is None
            assert terminal['endpoint']['path'] in received['argv']
            for stream in ('stdout', 'stderr'):
                assert received[stream] == binding(data(prefix + verb + '.' + stream))
        assert f'forwarded_transition_count={sum(cfg[1:])}\n'.encode() in data(prefix + 'run.stdout')
        assert endpoint['full_original_eight_observations'] and not endpoint['debug_assertions']
        population, history, warmup, sample_count = cfg
        assert [endpoint[key] for key in ('population', 'initial_history', 'warmup', 'sample_count')] == cfg
        assert len(endpoint['all_samples']) == warmup + sample_count
        assert endpoint['samples'] == endpoint['all_samples'][warmup:]
        for slot, sample in enumerate(endpoint['all_samples']):
            assert sample['index'] == slot and sample['position'] == history + slot + 1
            assert sample['exact_reply_history_record_support'] and sample['affected_entities'] == 1
            assert sample['response_sha256'] == products[f'responses/response-{slot:04}.json']['sha256']
        latencies = [sample['complete_ns'] for sample in endpoint['samples']]
        assert len(latencies) == sample_count and all(value > 0 for value in latencies)
        p50, p95 = (percentile(latencies, rank) for rank in (50, 95))
        assert (p50, p95) == (endpoint['p50_ns'], endpoint['p95_ns'])
        assert terminal['result']['phase_quantiles_ns']['complete_ns'] == {'50': p50, '95': p95}
        at_p95 = sorted(endpoint['samples'], key=lambda row: (row['complete_ns'], row['index']))[ceil(sample_count * .95) - 1]
        assert at_p95['complete_ns'] == p95
        if cell == 'smoke':
            assert cfg == [2, 8, 0, 2]
        else:
            assert (warmup, sample_count) == (8, 128)
        rows.append({'trial': name, 'cell': cell, 'cpu': placement[role], 'samples': sample_count,
                     'p50_ns': p50, 'p95_ns': p95, 'within_target': None if cell == 'smoke' else p95 <= LIMIT_NS,
                     'p95_operation': {key: at_p95[key] for key in ('index', 'prepare_ns',
                                       'commit_with_recovery_ns', 'delivery_ns')},
                     'exact_products': len(products), 'exact_restarts': 1})
    return rows


def recorded_outcome(files):
    def obj(name):
        return json.loads(files[name])

    previous = obj('prior/admission.json')
    quality = obj('prior/quality-audit.json')
    manifest = obj('prior/release-manifest.json')
    original = obj('prior/resident-audit.json')
    lifecycle = obj('prior/lifecycle-audit.json')
    assert quality['source'] == original['source'] == SOURCE and manifest['commit'] == SOURCE['commit']
    assert original['calculated_passes'] == 2 and original['measured_trials'] == 5
    assert quality['workspace']['passed'] == 1797 and quality['consumer']['passed'] == 143
    assert quality['journal_exits'] == {'86': 72, '87': 4} and quality['packaged_cases'] == 10
    assert obj('prior/readback-qualification.json')['commit'] == 'e277d901c8b773ae20797c59ceab817cd5b5d78a'
    assert obj('prior/readback-lifecycle.json')['commit'] == '205552dd722284a82580b8bc0e5b3ae946a8909c'
    assert manifest['versions'] == obj('prior/engine-info.json')
    expected_assets = {item['file'] + ': OK' for item in manifest['artifacts']} | {'release-manifest.json: OK'}
    assert set(files['prior/asset-check.log'].decode().splitlines()) == expected_assets
    assert b'Recomputed 16 exact restart results and 16 lifecycle outcomes' in files['prior/lifecycle-check.log']
    expected_endpoint = previous['endpoints']['candidate']
    assert expected_endpoint['tree'] == SOURCE['tree']
    repeat = campaign(files, 'repeat', tuple((cell, 'candidate') for cell in FROZEN), {'candidate': 0}, expected_endpoint)
    alternating = campaign(files, 'alternating', PAIR, {'baseline': 0, 'alternate': 4}, expected_endpoint)
    assert lifecycle['source'] == lifecycle['restart']['source'] == lifecycle['controls']['source'] == SOURCE
    assert len(lifecycle['restart']['restarts']) == len(lifecycle['controls']['observations']) == 16
    assert not lifecycle['restart']['physical_qualification'] and not lifecycle['controls']['physical_qualification']
    return {'source': SOURCE, 'p95_target_ns': LIMIT_NS, 'repeat': repeat, 'alternating': alternating,
            'original_passed': original['calculated_passes'], 'original_measured': original['measured_trials'],
            'production_qualified': False}


def verify(folder):
    outcome = recorded_outcome(load_bytes(folder))
    assert outcome == json.loads((folder / 'measurement-summary.json').read_bytes())
    return outcome


if __name__ == '__main__':
    result = verify(Path(__file__).resolve().parent)
    for key in ('repeat', 'alternating'):
        rows = [row for row in result[key] if row['within_target'] is not None]
        print(f'{key}: {sum(row["within_target"] for row in rows)}/{len(rows)} at or below 65 ms p95')
