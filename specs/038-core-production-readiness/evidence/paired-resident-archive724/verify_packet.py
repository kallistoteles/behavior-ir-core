"""Verify the exact source binding and raw qualification products."""

from hashlib import sha256
import io
import json
from math import ceil
from pathlib import Path
import tarfile

FORMAT = 'core038.paired-resident-archive724.v1'
DENIED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}

def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage724.tar.xz.part{slot:02d}"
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

SCHEDULE = [(cell, role) for cell, order in (
    ('n256-h8', ('qualified', 'archive', 'archive', 'qualified')),
    ('n256-h128', ('archive', 'qualified', 'qualified', 'archive'))) for role in order]
PHASES = ('complete_ns', 'prepare_ns', 'commit_with_recovery_ns', 'delivery_ns')


def quantile(samples, phase, percentile):
    values = sorted(row[phase] for row in samples)
    return values[ceil(percentile * len(values) / 100) - 1]


def verify(folder):
    files = load_bytes(folder)

    def json_file(path):
        return json.loads(files[path])

    profile = json_file('profile.json')
    origins = json_file('reproduction.json')
    result = json_file('results.json')
    admission = json_file('admission.json')
    transaction_audit = json_file('paired-audit.json')
    threshold = json_file('performance-contract.json')['statistics']['p95_limit_ns']
    assert threshold == profile['targets_ns']['p95'] == transaction_audit['p95_limit_ns'] == 65_000_000
    assert [tuple(row) for row in origins['trial_order']] == [tuple(row) for row in profile['schedule']] == SCHEDULE
    assert admission['profile'] == binding(files['profile.json'])
    assert admission['controller'] == binding(files['measure.py'])
    assert admission['mount'][:3] == profile['mount'] == ['/data', 'ext4', '/dev/vdb']
    assert len(admission['affinity']) == 1
    assert result['status'] == 'passed_scoped_exactness' and len(result['trials']) == len(SCHEDULE)
    assert 0 < result['elapsed_seconds'] <= profile['campaign_wall_seconds']
    assert not transaction_audit['qualification_trial_replaced'] and not origins['physical_device_qualification']
    endpoints = json_file('endpoints.json')['arms']
    assert endpoints == admission['endpoints']
    assert endpoints['qualified']['tree'] != endpoints['archive']['tree']
    assert endpoints['qualified']['dependencies'] == endpoints['archive']['dependencies']
    for role, entry in endpoints.items():
        prior_path = f'prior/{role}/audit.json'
        prior = json_file(prior_path)
        assert origins['original_results'][role] == {
            'source': prior['source'], 'audit': binding(files[prior_path]), 'endpoint': entry['endpoint']}
        prior_identifiers = json_file(f'prior/{role}/endpoints.json')
        assert entry == prior_identifiers['arms']['candidate'] == json_file(f'prior/{role}/admission.json')['endpoints']['candidate']
        assert prior['source']['tree'] == entry['tree']
        assert prior['p95_limit_ns'] == threshold and prior['measured_trials'] == 5
    assert origins['initial_archive_misses'] == [row['trial'] for row in json_file('prior/archive/audit.json')['trials']
                                                 if row['p95_target_met'] is False]

    rows = []
    for index, (cell, role) in enumerate(SCHEDULE, 1):
        name = f'{index:02}-{cell}-{role}'
        prefix = f'trials/{name}/'
        same = json_file(prefix + 'completed.json')
        assert same['name'] == name and same['tree'] == endpoints[role]['tree'] and same['endpoint'] == endpoints[role]['endpoint']
        assert same['result'] == result['trials'][name]
        original_bytes = files[f'qualify191/expected/{cell}.json']
        assert binding(original_bytes) == admission['inputs'][cell]['original_products']
        original = json.loads(original_bytes)
        assert original == json_file(prefix + 'products.json') and len(original) == same['result']['products']
        for operation in ('run', 'restart'):
            receipt = json_file(prefix + operation + '-receipt.json')
            assert receipt['stop'] is None and receipt['exit'] == 0
            assert same['endpoint']['path'] in receipt['argv']
            for stream in ('stdout', 'stderr'):
                assert receipt[stream] == binding(files[prefix + operation + '.' + stream])
        report = json_file(prefix + 'work/case/result.json')
        restart = json_file(prefix + 'work/case/restart-result.json')
        contract = json_file(prefix + 'work/case/restart-contract.json')
        assert restart['exact_original_response'] and restart['no_append']
        assert restart['history'] == contract['head'] == report['final_history']
        assert restart['response_sha256'] == contract['response_sha256'] == original['responses/restarted.json']['sha256']
        observed = report['samples']
        assert len(observed) == 128 and report['warmup'] == 8 and observed == report['all_samples'][report['warmup']:]
        timings = {phase: {str(tail): quantile(observed, phase, tail) for tail in (50, 95)} for phase in PHASES}
        for phase in PHASES:
            assert timings[phase] == same['result']['phase_quantiles_ns'][phase]
        assert timings['complete_ns'] == {'50': report['p50_ns'], '95': report['p95_ns']}
        by_latency = sorted(observed, key=lambda row: row['complete_ns'])
        tail = by_latency[ceil(len(observed) * 0.95) - 1]
        rows.append({'cell': cell, 'role': role, 'trial': name, 'boot': same['boot'],
                     'phase_quantiles_ns': timings, 'target_met': report['p95_ns'] <= threshold,
                     'complete_p95_sample': tail, 'products': len(original), 'restart_ns': restart['native_ns']})
    assert rows == transaction_audit['rows']
    assert len({row['boot'] for row in rows}) == 1
    pairs = []
    for cell in ('n256-h8', 'n256-h128'):
        qualified = [row for row in rows if row['cell'] == cell and row['role'] == 'qualified']
        archive = [row for row in rows if row['cell'] == cell and row['role'] == 'archive']
        for reference, candidate in zip(qualified, archive, strict=True):
            delta = {phase: candidate['phase_quantiles_ns'][phase]['95'] - reference['phase_quantiles_ns'][phase]['95']
                     for phase in PHASES}
            pairs.append({'cell': cell, 'qualified': reference['trial'], 'archive': candidate['trial'],
                          'archive_minus_qualified_p95_ns': delta})
    assert pairs == transaction_audit['pairs']
    assert (folder / 'paired-audit.json').read_bytes() == files['paired-audit.json']
    return transaction_audit


if __name__ == '__main__':
    result = verify(Path(__file__).resolve().parent)
    print(f"Verified {len(result['rows'])} exact guest runs and {len(result['pairs'])} interleaved comparisons.")
