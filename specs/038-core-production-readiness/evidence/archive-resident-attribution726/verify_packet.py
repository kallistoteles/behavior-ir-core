"""Verify the exact source binding and raw qualification products."""

from hashlib import sha256
import io
import json
from math import ceil
from pathlib import Path
import tarfile

FORMAT = 'core038.archive-resident-attribution726.v1'
DENIED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}

def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage726.tar.xz.part{slot:02d}"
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

ROLES = ('qualified','archive')


def percentile(values, rank):
    return sorted(values)[ceil(rank * len(values) / 100) - 1]


def verify(folder):
    files = load_bytes(folder)

    def json_file(name):
        return json.loads(files[name])

    origins = json_file('reproduction.json')['original_results']
    declared = json_file('profile.json')
    outcomes = json_file('results.json')
    admission = json_file('admission.json')
    audit = json_file('diagnostic-audit.json')
    previous = json_file('previous/paired-audit.json')
    assert all(not row['target_met'] for row in previous['rows']) and len(previous['rows']) == 8
    assert json_file('previous/wrapper-build.json')['wrapper'] == binding(files['phase_calls.c'])
    assert declared['schedule'] == [[case, role] for case in ('smoke','n256-h128') for role in ROLES]
    assert declared['mount'] == admission['mount'][:3] == ['/data', 'ext4', '/dev/vdb']
    assert admission['profile'] == binding(files['profile.json'])
    assert admission['controller'] == binding(files['measure.py'])
    assert outcomes['status'] == 'passed_scoped_exactness' and len(outcomes['trials']) == 4
    assert not audit['release_acceptance'] and audit['samples_per_role'] == 128
    for label in ('compile-wrapper','qualified-link','archive-link','qualified-runtime','archive-runtime'):
        prefix = f'receipts/{label}'
        receipt = json_file(prefix + '.json')
        assert receipt['exit'] == 0 and receipt['log'] == binding(files[prefix + '.log'])
    records = {}
    schedule = [(case, role) for case in ('smoke', 'n256-h128') for role in ROLES]
    for index, (case, role) in enumerate(schedule, 1):
        trial = f'{index:02}-{case}-{role}'
        reported = outcomes['trials'][trial]
        prefix = f'trials/{trial}/'
        terminal = json_file(prefix + 'completed.json')
        source = json_file(f'receipts/{role}-subject.json')
        assert terminal['tree'] == source['tree'] == origins[role]['source']['tree']
        assert terminal['endpoint'] == source['endpoint'] == admission['endpoints'][role]['endpoint']
        assert source['original'] == origins[role]['endpoint'] and source['endpoint'] != source['original']
        assert terminal['result'] == reported
        arm = admission['endpoints'][role]
        assert set(source['libraries']) == set(arm['libraries']) and source['model'] == arm['model']
        assert arm['libraries'] == source['libraries']
        assert '--wrap=fsync' in ' '.join(source['link']['argv']) and '--wrap=flock' in ' '.join(source['link']['argv'])
        products = json_file(prefix + 'products.json')
        expected = files[f'qualify191/expected/{case}.json']
        assert products == json.loads(expected) and binding(expected) == admission['inputs'][case]['original_products']
        assert len(products) == reported['products']
        for run in ('run','restart'):
            receipt = json_file(prefix + run + '-receipt.json')
            assert receipt['stop'] is None and receipt['exit'] == 0 and source['endpoint']['path'] in receipt['argv']
            for stream in ('stdout','stderr'):
                assert receipt[stream] == binding(files[prefix + run + '.' + stream])
        timing = json_file(prefix + 'work/case/result.json')
        recovered = json_file(prefix + 'work/case/restart-result.json')
        contract = json_file(prefix + 'work/case/restart-contract.json')
        assert recovered['no_append'] and recovered['exact_original_response']
        assert recovered['history'] == contract['head'] == timing['final_history']
        assert recovered['response_sha256'] == contract['response_sha256'] == products['responses/restarted.json']['sha256']
        samples = timing['samples']
        if case == 'smoke':
            assert len(samples) == 2 and timing['warmup'] == 0
            continue
        assert len(samples) == 128 and timing['warmup'] == 8 and samples == timing['all_samples'][8:]
        [observed] = [row for row in audit['records'] if row['role'] == role]
        assert observed['products'] == len(products) and observed['tree'] == terminal['tree']
        assert len(observed['samples']) == 128
        for raw, entry in zip(samples, observed['samples'], strict=True):
            support_file, support_dir, event_file, event_dir = raw['commit_sync_ns_each']
            reply_file, reply_dir = raw['delivery_sync_ns_each']
            expected_sync = support_file + support_dir + event_file + event_dir
            expected_residual = raw['commit_with_recovery_ns'] - raw['commit_lock_ns'] - expected_sync
            assert expected_residual >= 0
            assert entry == {'index': raw['index'], 'complete_ns': raw['complete_ns'], 'prepare_ns': raw['prepare_ns'],
                             'commit_wall_ns': raw['commit_with_recovery_ns'], 'commit_cpu_ns': raw['commit_cpu_ns'],
                             'commit_sync_ns': expected_sync, 'commit_lock_ns': raw['commit_lock_ns'],
                             'support_file_sync_ns': support_file,'support_dir_sync_ns': support_dir,
                             'event_file_sync_ns': event_file,'event_dir_sync_ns': event_dir,
                             'delivery_sync_ns': reply_file + reply_dir,
                             'commit_wall_outside_measured_calls_ns': expected_residual}
        rows = observed['samples']
        slow = sorted(rows,key=lambda row: row['complete_ns'],reverse=True)[:7]
        assert observed['slowest_operation_indexes'] == [row['index'] for row in slow]
        keys = set(rows[0]) - {'index'}
        assert observed['slowest_operations_median_ns'] == {key:percentile([row[key] for row in slow],50) for key in keys}
        for rank in (50,95):
            assert observed['quantiles_ns'][str(rank)] == {key:percentile([row[key] for row in rows],rank) for key in keys}
        assert observed['quantiles_ns']['95']['complete_ns'] == timing['p95_ns']
        records[role] = observed
    assert set(records) == set(ROLES)
    assert (folder / 'diagnostic-audit.json').read_bytes() == files['diagnostic-audit.json']
    return records


if __name__ == '__main__':
    result = verify(Path(__file__).resolve().parent)
    print(f'Verified {len(result)} independently derived sync and CPU timing cohorts.')
