"""Verify the exact source binding and raw qualification products."""

from bisect import bisect_left, bisect_right
from hashlib import sha256
import io
import json
from math import ceil
from pathlib import Path
from statistics import median
import tarfile

FORMAT = 'core038.guest-device-latency730.v1'
DENIED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}

def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage730.tar.xz.part{slot:02d}"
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

SOURCE = '919aa091db78e3a2331f121c0ccd27f77c0e8010'
SCHEDULE = ['smoke', 'n256-h128', 'n256-h128']


def verify(folder):
    files = load_bytes(folder)

    def obj(name):
        return json.loads(files[name])

    profile, admission, outcomes, analysis = [obj(name + '.json') for name in ('profile', 'admission', 'results', 'analysis')]
    prior = obj('previous/failed-repeat.json')
    assert prior['trials']['05-n256-h128-candidate']['phase_quantiles_ns']['complete_ns']['95'] == 403_346_349
    assert obj('previous/readback.json')['commit'] == '4a79339c3c60c64904f87f0f0169d7c62efe21ea'
    assert obj('previous/scheduler-readback.json')['commit'] == 'f129c1b6af2cd25430e7663d5123b370d5086879'
    assert admission['profile'] == binding(files['profile.json'])
    assert admission['controller'] == binding(files['measure.py'])
    assert admission['mount'][:3] == profile['mount'] == ['/data', 'ext4', '/dev/vdb']
    assert profile['targets_ns'] == {'p95': 65_000_000}
    assert profile['schedule'] == [[case, 'archive'] for case in SCHEDULE]
    assert admission['affinity'] == [profile['worker_cpu']] == [0]
    assert admission['controller_affinity'] == profile['controller_cpus'] == [6, 7]
    assert admission['endpoints'] == obj('endpoints.json')['arms']
    instrumented = admission['endpoints']['archive']
    baseline = obj('previous/endpoints.json')['arms']['candidate']
    assert instrumented['tree'] == baseline['tree'] == SOURCE and instrumented['libraries'] == baseline['libraries']
    assert instrumented['endpoint'] != baseline['endpoint']
    assert analysis['telemetry'] == binding(files['guest-block-samples.json'])
    telemetry = obj('guest-block-samples.json')
    samples = telemetry['rows']
    assert not telemetry['errors'] and len(samples) > 100
    starts = [sample[0] for sample in samples]
    assert starts == sorted(set(starts))
    assert all(len(sample[3]) == 17 and sample[1] >= sample[0] for sample in samples)
    assert outcomes['status'] == 'passed_scoped_exactness' and len(outcomes['trials']) == len(analysis['rows']) == 3
    assert 0 < outcomes['elapsed_seconds'] <= profile['campaign_wall_seconds']
    for index, cell in enumerate(SCHEDULE, 1):
        name = f'{index:02}-{cell}-archive'
        prefix = f'trials/{name}/'
        terminal = obj(prefix + 'completed.json')
        assert terminal['name'] == name and terminal['tree'] == SOURCE
        assert terminal['result'] == outcomes['trials'][name]
        assert terminal['endpoint'] == instrumented['endpoint']
        products = obj(prefix + 'products.json')
        expected = f'qualify191/expected/{cell}.json'
        assert products == obj(expected) and terminal['result']['products'] == len(products)
        assert admission['inputs'][cell]['original_products'] == binding(files[expected])
        for phase in ('run', 'restart'):
            receipt = obj(prefix + phase + '-receipt.json')
            assert receipt['exit'] == 0 and receipt['stop'] is None
            assert terminal['endpoint']['path'] in receipt['argv']
            for stream in ('stdout', 'stderr'):
                assert receipt[stream] == binding(files[prefix + phase + '.' + stream])
        timing = obj(prefix + 'work/case/result.json')
        recovery = obj(prefix + 'work/case/restart-result.json')
        assert recovery['exact_original_response'] and recovery['no_append'] and recovery['history'] == timing['final_history']
        assert recovery['response_sha256'] == products['responses/restarted.json']['sha256']
        row = analysis['rows'][index - 1]
        assert (row['trial'], row['product_count'], row['exact_restart']) == (name, len(products), True)
        runs = timing['samples']
        assert len(runs) == (2 if cell == 'smoke' else 128) == row['sample_count']
        ordered = sorted(r['complete_ns'] for r in runs)
        assert ordered[ceil(len(ordered) * .95) - 1] == row['p95_ns'] == timing['p95_ns']
        assert sum(t > 65_000_000 for t in ordered) == row['over_65ms']
        assert max(ordered) < 100_000_000 and row['over_100ms'] == row['over_200ms'] == 0
        for measured, raw in zip(row['operations'], runs, strict=True):
            assert (measured['index'], measured['complete_ns']) == (raw['index'], raw['complete_ns'])
            for phase in ('commit', 'delivery'):
                observation = measured[phase]
                exact_calls = raw[f'{phase}_sync_ns_each']
                assert len(exact_calls) == (4 if phase == 'commit' else 2)
                assert observation['sync_each_ns'] == exact_calls and observation['sync_ns'] == sum(exact_calls)
                assert observation['runnable_ns'] == raw[f'{phase}_scheduler'][0]
                assert observation['cpu_ns'] == raw[f'{phase}_cpu_ns']
                begin = raw[f'{phase}_begin_epoch_ns']
                end = raw[f'{phase}_end_epoch_ns']
                before = samples[bisect_right(starts, begin) - 1]
                after = samples[bisect_left(starts, end)]
                assert before[0] <= begin < end <= after[0]
                dev = observation['device_window']
                assert dev['coverage_ns'] == after[0] - before[0]
                assert dev['write_wait_ms'] == after[3][7] - before[3][7]
                assert dev['flush_wait_ms'] == after[3][16] - before[3][16]
                assert dev['guest_io_pressure_some_us'] == after[4]['some'] - before[4]['some']
        slowest = sorted(row['operations'], key=lambda item: -item['complete_ns'])[:7]
        assert row['slowest_operations'] == slowest
        if cell != 'smoke':
            for span in ('commit', 'delivery'):
                for field in ('sync_ns', 'runnable_ns', 'cpu_ns', 'wall_ns'):
                    assert row['slowest_seven_median'][span][field] == median(item[span][field] for item in slowest)
    for row in analysis['rows']:
        del row['operations']
    assert json.loads((folder / 'measurement-summary.json').read_bytes()) == analysis
    print('Verified 256 timed observations, two smoke observations and three exact no-append restarts.')


if __name__ == '__main__':
    verify(Path(__file__).resolve().parent)
