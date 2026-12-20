"""Recompute the admission timings and verify exact standalone read products."""

import argparse
from collections import Counter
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
SUPPORTED = ['0.4', '0.5', '0.6', '0.7', '0.8']
MODES = {'fresh-admission', 'retained-admission', 'read-request', 'decode-definition',
         'builder-fresh', 'builder-retained', 'prepared-execution'}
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


def check_cell(cpu, record, case):
    assert set(record) == {'case', 'mode', 'samples_ns', 'worker_stdout',
                           'compared_exit', 'compared_output', 'quantiles_ns'}
    assert record['compared_exit'] == case['exit']
    assert record['compared_output'] == case['original'] == case['candidate']
    samples = record['samples_ns']
    assert len(samples) == 136 and all(type(ns) is int and ns > 0 for ns in samples)
    expected = f'cpu\t{cpu}\n' + ''.join(f'{index}\t{ns}\n' for index, ns in enumerate(samples))
    assert record['worker_stdout'] == binding(expected.encode())
    measured = sorted(samples[8:])
    computed = {'p50_ns': measured[63], 'p95_ns': measured[121]}
    assert record['quantiles_ns'] == computed
    return computed


def controls(cpu, record, case):
    def missing_product(row):
        row['compared_output']['bytes'] += 1

    def missing_sample(row):
        row['samples_ns'].pop()

    def invalid_quantile(row):
        row['quantiles_ns']['p95_ns'] += 1

    for mutate in (missing_product, missing_sample, invalid_quantile):
        candidate = deepcopy(record)
        mutate(candidate)
        try:
            check_cell(cpu, candidate, case)
        except AssertionError:
            continue
        raise ValueError(f'checker accepted {mutate.__name__}')


def inspect(root, manifest):
    assert manifest['source'] == SOURCE
    runs = {'measured': 'forward', 'repeated': 'reverse'}
    frozen = load(root / 'frozen/freeze.json')
    read_build = load(root / 'worker-build.json')
    release = load(root / 'release-status.json')
    assert frozen['source'] == read_build['source'] == release['source'] == SOURCE
    assert release['status'] == 'passed' and release['exit'] == 0
    assert frozen['cli'] == read_build['packaged_cli'] == release['artifacts'][CLI]
    assert frozen['cli']['sha256'] == CANDIDATE_SHA
    assert frozen['earlier_cli']['sha256'] == BASELINE_SHA
    assert frozen['worker'] == read_build['worker']
    assert set(read_build['libraries']) == {'behavior_core'}
    assert read_build['target'] == 'x86_64-unknown-linux-musl'
    assert frozen['build'] == binding((root / 'worker-build.json').read_bytes())
    for name, metadata in frozen['scripts'].items():
        assert metadata == binding((root / name).read_bytes())
    for name, metadata in frozen['files'].items():
        assert metadata == binding((root / 'frozen' / name).read_bytes())
    assert frozen['profiles'] == SUPPORTED
    assert frozen['warmup'] == 8 and frozen['samples'] == 128
    oracle = runpy.run_path(str(root / 'cases.py'))
    cases = oracle['make_plan'](root / 'frozen/fixtures')
    outcomes = Counter()
    for expected, case in zip(cases, frozen['cases'], strict=True):
        assert case['expected'] == expected['expected'] and case['name'] == expected['name']
        assert case['profile'] == expected['module']['ir_version']
        assert case['wire_decodes'] == expected['wire_decodes']
        location = root / 'frozen/inputs' / case['name']
        for field in ('module', 'definition', 'call'):
            assert (location / f'{field}.json').read_bytes() == oracle['canonical'](expected[field])
        assert (location / 'request.json').read_bytes() == oracle['canonical'](oracle['request'](expected))
        stdout = (location / 'original.stdout').read_bytes()
        assert binding(stdout) == case['original'] == case['candidate']
        oracle['check_outcome'](expected, case['exit'], stdout)
        modes = {'fresh-admission', 'retained-admission', 'read-request'}
        if case['wire_decodes']:
            modes |= {'decode-definition', 'builder-fresh', 'builder-retained'}
        if case['expected']['kind'] != 'ADMISSION_ERROR':
            modes.add('prepared-execution')
        assert set(case['routes']) == modes and len(case['routes']) == len(modes)
        outcomes[case['expected']['kind']] += 1
    assert len(cases) == 34
    wanted = [(case['name'], mode) for case in frozen['cases'] for mode in case['routes']]
    assert len(wanted) == len(set(wanted)) == 209
    by_case = {case['name']: case for case in frozen['cases']}
    assert [(cell['case'], cell['mode']) for cell in frozen['cells']] == wanted
    grouped = {mode: [] for mode in sorted(MODES)}
    samples = 0
    for name, order in runs.items():
        report = load(root / name / 'report.json')
        assert report['source'] == SOURCE and report['freeze'] == binding((root / 'frozen/freeze.json').read_bytes())
        assert report['status'] == 'passed_exact_read_admission_diagnostics' and report['order'] == order
        assert report['host']['worker_cpu'] == frozen['worker_cpu']
        assert report['host']['controller_cpus'] == frozen['controller_cpus']
        assert report['host']['mount'][:3] == ['/data', 'ext4', '/dev/vdb']
        sequence = wanted if order == 'forward' else list(reversed(wanted))
        for index, ((case_name, mode), record) in enumerate(zip(sequence, report['cells'], strict=True)):
            assert record['case'] == case_name and record['mode'] == mode
            result = check_cell(frozen['worker_cpu'], record, by_case[case_name])
            if index == 0 and order == 'forward':
                controls(frozen['worker_cpu'], record, by_case[case_name])
            grouped[mode].append(result['p95_ns'])
            samples += len(record['samples_ns'])
    return {'source': SOURCE, 'cases': len(cases), 'outcomes': dict(outcomes), 'cells_per_run': len(wanted),
            'compared_samples': samples, 'p95_ranges_ns': {
                mode: [min(values), max(values)] for mode, values in grouped.items()},
            'verifier_controls_rejected': 3}


def verify(archive, manifest):
    assert binding(archive.read_bytes()) == manifest['archive']
    with tempfile.TemporaryDirectory(prefix='core-read-admission-') as name:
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
