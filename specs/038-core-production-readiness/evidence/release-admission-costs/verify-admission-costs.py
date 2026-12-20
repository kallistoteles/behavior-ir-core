"""Validate the frozen admission campaign and recompute every reported quantile."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import tarfile
import tempfile

EXCLUDED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}
SOURCE = {'commit': '42003d56d72d38ef83177634b52a956372626cd4',
          'tree': '919aa091db78e3a2331f121c0ccd27f77c0e8010'}
CLI = 'behavior-0.16.0-x86_64-linux-musl'
RUNS = ('measured', 'repeated')


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def load(root, name):
    return json.loads((root / name).read_bytes())


def extract(archive, manifest, directory):
    seen = set()
    with tarfile.open(archive, 'r:xz') as packed:
        for member in packed:
            relative = Path(member.name)
            assert member.isfile() and not relative.is_absolute() and '..' not in relative.parts
            assert not EXCLUDED.intersection(relative.parts)
            assert member.name not in seen and member.name in manifest['files']
            assert member.size == manifest['files'][member.name]['bytes'] <= 4 * 1024**2
            raw = packed.extractfile(member).read()
            assert binding(raw) == manifest['files'][member.name]
            seen.add(member.name)
            path = directory / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o755 if member.name == 'admission_worker' else 0o644)
    assert seen == manifest['files'].keys()


def inspect_cases(root, plan):
    modes = [
        *((f'wire-0{version}', ('cli', 'report', 'wire', 'encode')) for version in range(4, 9)),
        ('dependency-cycle', ('cli', 'report', 'wire', 'encode')),
        *((f'declarations-{count}', ('cli', 'report', 'wire', 'encode', 'builder-new', 'builder-finish'))
          for count in (1, 128)),
        *((name, ('cli', 'migration-fresh', 'migration-retained'))
          for name in ('cultures_v1_to_v2', 'partial_enum_map')),
        ('archived-policy-pair', ('policy-pair',)),
    ]
    assert [case['id'] for case in plan['cases']] == [f'{name}--{mode}' for name, group in modes for mode in group]
    for case in plan['cases']:
        original = (root / 'frozen' / case['stdout']).read_bytes()
        errors = (root / 'frozen' / case['stderr']).read_bytes()
        assert not errors
        name = case['workload']
        assert case['id'] == f"{name}--{case['mode']}"
        assert case['exit'] == (2 if name in {'dependency-cycle', 'partial_enum_map'} else 0)
        if name == 'archived-policy-pair':
            expected = dict(zip(('execution', 'evidence'), [load(root / 'frozen', item) for item in case['inputs']], strict=True))
            assert json.loads(original) == expected
        else:
            assert json.loads(original)['ok'] is (case['exit'] == 0)
        if name.startswith('wire-'):
            wire = load(root / 'frozen', case['inputs'][0])
            assert wire['ir_version'] == '0.' + name[-1]
        if name.startswith('declarations-'):
            wire = load(root / 'frozen', case['inputs'][0])
            assert len(wire['entities']) == int(name.split('-')[-1])


def inspect_run(root, run, plan):
    launch = load(root, f'{run}/launch.json')
    result = load(root, f'{run}/result.json')
    assert launch['freeze'] == binding((root / 'frozen/freeze.json').read_bytes())
    assert result['source'] == SOURCE and result['host'] == launch['host']
    assert 0 < result['elapsed_seconds'] < plan['limits']['wall_seconds']
    assert 0 < result['process_children_peak_kib'] * 1024 <= plan['limits']['child_address_space_bytes']
    cpu, = result['host']['affinity']
    assert cpu in result['host']['allowed_before']
    assert result['host']['filesystem_free_bytes'] >= plan['limits']['min_data_free_bytes']
    assert len(result['rows']) == len(plan['cases'])
    for case, row in zip(plan['cases'], result['rows'], strict=True):
        assert case['id'] == row['id'] and case['mode'] == row['mode']
        assert re.fullmatch(r'[a-z0-9_][a-z0-9_-]+', row['id'])
        cell = root / run / row['id']
        assert row == load(cell, 'result.json')
        assert row['product'] == plan['files'][case['stdout']]
        raw = (cell / 'timings.tsv').read_bytes()
        assert binding(raw) == row['timings']
        lines = raw.decode().splitlines()
        if case['mode'] != 'cli':
            assert not (cell / 'stderr').read_bytes()
            assert lines.pop(0) == f'cpu\t{cpu}'
        assert len(lines) == row['compared'] == 136
        assert row['warmups'] == 8 and row['samples'] == 128
        samples = []
        for sequence, line in enumerate(lines):
            index, elapsed = map(int, line.split('\t'))
            assert index == sequence and 0 < elapsed <= row['cell_wall_ns']
            samples.append(elapsed)
        assert sum(samples) <= row['cell_wall_ns']
        # The nearest ranks for 128 measured samples are 64 and 122.
        sorted_values = sorted(samples[8:])
        assert (row['p50_ns'], row['p95_ns'], row['max_ns']) == (sorted_values[63], sorted_values[121], sorted_values[-1])
    return result


def inspect(root, manifest):
    assert manifest['source'] == SOURCE
    plan = load(root, 'frozen/freeze.json')
    assert plan['subject'] == SOURCE and plan['warmup'] == 8 and plan['samples'] == 128
    assert binding((root / 'release-status.json').read_bytes()) == plan['release_receipt']
    prior_release = load(root, 'release-status.json')
    assert prior_release['source'] == SOURCE and prior_release['status'] == 'passed' and prior_release['exit'] == 0
    assert plan['cli'] == prior_release['artifacts'][CLI]
    assert plan['release_inputs'] == prior_release['inputs']
    assert plan['worker']['shell_profile'] == prior_release['shell_profile']
    assert plan['worker']['binary'] == binding((root / 'admission_worker').read_bytes())
    assert plan['worker']['log'] == binding((root / 'compile.log').read_bytes())
    actual = {p.relative_to(root / 'frozen').as_posix(): binding(p.read_bytes())
              for p in (root / 'frozen').rglob('*') if p.is_file() and p.name != 'freeze.json'}
    assert plan['files'] == actual
    for name, expected in plan['harness'].items():
        assert binding((root / name).read_bytes()) == expected

    inspect_cases(root, plan)
    results = [inspect_run(root, name, plan) for name in RUNS]
    assert results[0]['host']['affinity'] == results[1]['host']['affinity']
    return {'source': SOURCE, 'runs': len(RUNS), 'cells_per_run': len(plan['cases']),
            'exact_products_compared': sum(cell['compared'] for run in results for cell in run['rows']),
            'largest_p95_ns': max(cell['p95_ns'] for run in results for cell in run['rows'])}


def verify(archive, manifest):
    assert binding(archive.read_bytes()) == manifest['archive']
    with tempfile.TemporaryDirectory(prefix='core-admission-costs-') as name:
        target = Path(name)
        extract(archive, manifest, target)
        return inspect(target, manifest)


if __name__ == '__main__':
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('manifest', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, load(args.manifest.parent, args.manifest.name)), indent=2))
