"""Recompute program and policy measurements and verify frozen complete products."""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import tarfile
import tempfile

SOURCE = {'commit': '42003d56d72d38ef83177634b52a956372626cd4',
          'tree': '919aa091db78e3a2331f121c0ccd27f77c0e8010'}
CLI = 'behavior-0.16.0-x86_64-linux-musl'
BASELINE_SHA = 'eb029e24c60a9c2f8fc3bc24a7e78d2459a6c0ae42b4c2891f22038930177eb1'
CANDIDATE_SHA = '98c4982c45909e67a53729183a385c644bc72a8403168a778dafde8e3878bb25'
EXCLUDED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def load(path):
    return json.loads(path.read_bytes())


def extract(archive, manifest, directory):
    seen = set()
    with tarfile.open(archive, 'r:xz') as packed:
        for member in packed:
            name = Path(member.name)
            assert member.isfile() and not name.is_absolute() and '..' not in name.parts
            assert not EXCLUDED.intersection(name.parts) and member.name not in seen
            assert member.name in manifest['files']
            assert member.size == manifest['files'][member.name]['bytes'] <= 2 * 1024**2
            raw = packed.extractfile(member).read()
            assert binding(raw) == manifest['files'][member.name]
            seen.add(member.name)
            path = directory / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
    assert seen == manifest['files'].keys()


def check_cell(cpu, record, expected):
    assert set(record) == {'case', 'kind', 'mode', 'samples_ns', 'worker_stdout',
                           'compared_object', 'quantiles_ns'}
    assert record['compared_object'] == binding(expected)
    times = record['samples_ns']
    assert len(times) == 136 and all(type(ns) is int and ns > 0 for ns in times)
    output = f'cpu\t{cpu}\n' + ''.join(f'{index}\t{ns}\n' for index, ns in enumerate(times))
    assert record['worker_stdout'] == binding(output.encode())
    measured = sorted(times[8:])
    computed = {'p50_ns': measured[63], 'p95_ns': measured[121]}
    assert record['quantiles_ns'] == computed
    return computed


def controls(cpu, record, expected):
    variants = [deepcopy(record) for _ in range(3)]
    variants[0]['compared_object']['bytes'] += 1
    variants[1]['samples_ns'].pop(0)
    variants[2]['quantiles_ns']['p95_ns'] += 1
    for changed in variants:
        try:
            check_cell(cpu, changed, expected)
        except AssertionError:
            continue
        raise ValueError('checker accepted a changed product, sample set, or quantile')


def inspect(root, manifest):
    assert manifest['source'] == SOURCE
    inputs = root / 'frozen'
    frozen = load(inputs / 'freeze.json')
    build = load(root / 'worker-build.json')
    release = load(root / 'release-status.json')
    assert frozen['source'] == build['source'] == release['source'] == SOURCE
    assert release['status'] == 'passed' and release['exit'] == 0
    assert frozen['cli'] == build['packaged_cli'] == release['artifacts'][CLI]
    assert frozen['cli']['sha256'] == CANDIDATE_SHA and frozen['earlier_cli']['sha256'] == BASELINE_SHA
    assert frozen['worker'] == build['worker']
    assert set(build['libraries']) == {'behavior_core', 'behavior_engine', 'serde_json'}
    assert build['target'] == 'x86_64-unknown-linux-musl'
    assert frozen['build'] == binding((root / 'worker-build.json').read_bytes())
    for name, metadata in frozen['scripts'].items():
        assert metadata == binding((root / name).read_bytes())
    for name, metadata in frozen['files'].items():
        assert metadata == binding((inputs / name).read_bytes())
    assert frozen['samples'] == 128 and frozen['warmup'] == 8

    oracle = runpy.run_path(str(root / 'cases.py'))
    canonical = oracle['canonical']
    program_plan = oracle['program_plan']()
    assert set(program_plan) == set(frozen['program_outputs'])
    for name, program in program_plan.items():
        assert (inputs / 'program-modules' / f'{name}.json').read_bytes() == canonical(program)
        raw = (inputs / 'program-reports' / f'{name}.json').read_bytes()
        expected = frozen['program_outputs'][name]
        assert expected['candidate'] == expected['earlier'] == binding(raw)
        assert expected['exit'] == (0 if json.loads(raw)['ok'] else 2)
    assert set(frozen['archive_inputs']) == {'action', 'migration'}
    plan = oracle['cases'](inputs)
    kinds = Counter(row['input']['kind'] for row in plan)
    assert len(plan) == 91 and kinds['genesis'] == 50 and kinds['archive'] == 2 and kinds['module'] == 11
    expected_files = {}
    wanted = []
    for row in plan:
        kind, name = row['input']['kind'], row['name']
        location = inputs / 'inputs' / name
        assert (location / 'case.json').read_bytes() == canonical(row['input'])
        values = {'admission': canonical(row['expected']), 'decoded': canonical(row['input']['document'])}
        for product, expected in values.items():
            assert (location / f'{product}.json').read_bytes() == expected
        for mode in row['modes']:
            wanted.append({'case': name, 'mode': mode, 'kind': kind})
            expected_files[(name, mode)] = values['decoded' if mode == 'decode-json' else 'admission']
    assert len(wanted) == len(expected_files) == 264 and frozen['cells'] == wanted

    grouped = defaultdict(list)
    samples = 0
    for name, order in (('measured', 'forward'), ('repeated', 'reverse')):
        report = load(root / name / 'report.json')
        assert report['source'] == SOURCE and report['freeze'] == binding((inputs / 'freeze.json').read_bytes())
        assert report['status'] == 'passed_exact_policy_admission_diagnostics' and report['order'] == order
        assert report['host']['worker_cpu'] == frozen['worker_cpu']
        assert report['host']['controller_cpus'] == frozen['controller_cpus']
        assert report['host']['mount'][:3] == ['/data', 'ext4', '/dev/vdb']
        sequence = wanted if order == 'forward' else list(reversed(wanted))
        for index, (cell, record) in enumerate(zip(sequence, report['cells'], strict=True)):
            assert all(record[key] == value for key, value in cell.items())
            expected = expected_files[(cell['case'], cell['mode'])]
            result = check_cell(frozen['worker_cpu'], record, expected)
            if index == 0 and order == 'forward':
                controls(frozen['worker_cpu'], record, expected)
            grouped[(cell['kind'], cell['mode'])].append(result['p95_ns'])
            samples += len(record['samples_ns'])
    return {'source': SOURCE, 'cases': len(plan), 'case_kinds': dict(kinds), 'cells_per_run': len(wanted),
            'compared_samples': samples, 'p95_ranges_ns': {
                kind + '/' + mode: [min(values), max(values)] for (kind, mode), values in sorted(grouped.items())},
            'verifier_controls_rejected': 3}


def verify(archive, manifest):
    assert binding(archive.read_bytes()) == manifest['archive']
    with tempfile.TemporaryDirectory(prefix='core-policy-admission-') as name:
        target = Path(name)
        extract(archive, manifest, target)
        return inspect(target, manifest)


if __name__ == '__main__':
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('manifest', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, load(args.manifest)), indent=2))
