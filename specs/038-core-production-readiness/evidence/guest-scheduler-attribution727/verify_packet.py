"""Verify the exact source binding and raw qualification products."""

from hashlib import sha256
import io
import json
from math import ceil
from pathlib import Path
from statistics import median
import tarfile

FORMAT = 'core038.guest-scheduler-attribution727.v1'
DENIED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}

def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage727.tar.xz.part{slot:02d}"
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
    audit = json_file('scheduler-audit.json')
    probe = json_file('scheduler-probe.json')
    assert audit['probe'] == probe and admission['affinity'] == [probe['cpu']]
    assert probe['guest_runnable_delay_visible'] and probe['context_switch_control_visible']
    contended = probe['contended_cpu_work']
    assert contended['runnable_delay_ns'] >= 30_000_000 and contended['involuntary_switches'] > 0
    sleep = probe['voluntary_sleep']
    assert sleep['runnable_delay_ns'] < 10_000_000 and sleep['voluntary_switches'] > 0
    assert json_file('previous/sync-readback.json')['commit'] == 'd957aafdbc3611669bc65d11e80efa0f144884e7'
    previous = json_file('previous/paired-audit.json')
    assert all(not row['target_met'] for row in previous['rows']) and len(previous['rows']) == 8
    assert json_file('previous/wrapper-build.json')['wrapper'] == binding(files['phase_calls.c'])
    assert declared['schedule'] == [[case, role] for case in ('smoke','n256-h128') for role in ROLES]
    assert declared['mount'] == admission['mount'][:3] == ['/data', 'ext4', '/dev/vdb']
    assert admission['profile'] == binding(files['profile.json'])
    assert admission['controller'] == binding(files['measure.py'])
    assert outcomes['status'] == 'passed_scoped_exactness' and len(outcomes['trials']) == 4
    assert not audit['release_acceptance'] and len(audit['records']) == 4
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
        row = audit['records'][index - 1]
        assert (row['cell'], row['role'], row['tree'], row['products']) == (case, role, terminal['tree'], len(products))
        assert row['timing'] == binding(files[prefix + 'work/case/result.json'])
        assert row['restart'] == {'exact': True, 'no_append': True}
        if case == 'smoke':
            assert len(samples) == 2 and timing['warmup'] == 0
            assert 'p95_ns' not in row
            continue
        assert len(samples) == 128 and timing['warmup'] == 8 and samples == timing['all_samples'][8:]
        assert len(row['samples']) == 128
        seen = []
        for raw, entry in zip(samples, row['samples'], strict=True):
            assert entry['index'] == raw['index'] and entry['complete_ns'] == raw['complete_ns']
            assert len(raw['commit_sync_ns_each']) == 4 and len(raw['delivery_sync_ns_each']) == 2
            assert entry['commit_sync_ns'] == sum(raw['commit_sync_ns_each'])
            assert entry['delivery_sync_ns'] == sum(raw['delivery_sync_ns_each'])
            assert entry['commit_lock_ns'] == raw['commit_lock_ns']
            for phase, key in zip(('prepare', 'commit', 'delivery'),
                                  ('prepare_ns', 'commit_with_recovery_ns', 'delivery_ns'), strict=True):
                elapsed = raw[key]
                cpu = raw[phase + '_cpu_ns']
                queued, voluntary, involuntary = raw[phase + '_scheduler']
                assert cpu > 0 and min(queued, voluntary, involuntary) >= 0
                assert entry[phase + '_wall_ns'] == elapsed
                assert entry[phase + '_cpu_ns'] == cpu
                assert entry[phase + '_runnable_ns'] == queued
                assert entry[phase + '_wall_minus_cpu_ns'] == elapsed - cpu
                assert entry[phase + '_unattributed_ns'] == elapsed - cpu - queued
                assert entry[phase + '_voluntary_switches'] == voluntary
                assert entry[phase + '_involuntary_switches'] == involuntary
            seen.append(entry)
        longest = sorted(seen, key=lambda operation: operation['complete_ns'])[-7:][::-1]
        assert row['slowest_indexes'] == [operation['index'] for operation in longest]
        assert row['p95_ns'] == timing['p95_ns'] == percentile([operation['complete_ns'] for operation in seen], 95)
        for name in set(seen[0]) - {'index'}:
            middle = median([operation[name] for operation in seen])
            top = median([operation[name] for operation in longest])
            assert row['all_medians'][name] == middle and row['slowest_medians'][name] == top
            assert row['slowest_minus_all'][name] == top - middle
        records[role] = row
    assert set(records) == set(ROLES)
    assert (folder / 'scheduler-audit.json').read_bytes() == files['scheduler-audit.json']
    return records


if __name__ == '__main__':
    result = verify(Path(__file__).resolve().parent)
    print(f'Verified {len(result)} independently derived guest scheduler cohorts with exact products and restart.')
