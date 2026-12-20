"""Recompute the acceptance counts from the exact published comparison bytes."""

import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import tarfile
import tempfile

PROHIBITED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir',
              'feature-before038.json', 'protected-source'}
SOURCE = {'commit': '42003d56d72d38ef83177634b52a956372626cd4',
          'tree': '919aa091db78e3a2331f121c0ccd27f77c0e8010'}
BASELINE = '63a8c164523275e06ac1d7dc5330db4a899c9d99'


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def load(path):
    return json.loads(path.read_bytes())


def check_raw(root, receipt):
    for arm in ('baseline', 'candidate'):
        dest = root / arm
        expected = receipt[arm]
        streams = {'stdout': expected['stdout'], 'stderr': expected['stderr']}
        if 'side_record' in expected:
            streams['record.json'] = expected['side_record']
        if 'replay' in expected:
            streams['replay.stdout'] = expected['replay']['stdout']
            streams['replay.stderr'] = expected['replay']['stderr']
            assert expected['replay']['exit'] == 0
            assert load(dest / 'replay.stdout')['matches'] is True
        assert {file.name for file in dest.iterdir()} == set(streams)
        for name, pin in streams.items():
            raw = (dest / name).read_bytes()
            assert binding(raw) == pin
            other = 'candidate' if arm == 'baseline' else 'baseline'
            peer = root / other / name
            assert peer.is_file(), f'missing {other}/{name}'
            assert peer.read_bytes() == raw
    assert receipt['baseline'] == receipt['candidate']


def controls():
    cases = ('changed_stdout', 'changed_exit', 'missing_stderr')
    for problem in cases:
        with tempfile.TemporaryDirectory(prefix='release-comparison-control-') as name:
            root = Path(name)
            receipt = {}
            for arm in ('baseline', 'candidate'):
                directory = root / arm
                directory.mkdir()
                stdout, stderr = b'fixed record', b''
                (directory / 'stdout').write_bytes(stdout)
                (directory / 'stderr').write_bytes(stderr)
                receipt[arm] = {'exit': 0, 'stdout': binding(stdout), 'stderr': binding(stderr)}
            check_raw(root, receipt)
            if problem == 'changed_stdout':
                (root / 'candidate/stdout').write_bytes(b'changed record')
            elif problem == 'changed_exit':
                receipt['candidate']['exit'] = 1
            else:
                (root / 'candidate/stderr').unlink()
            try:
                check_raw(root, receipt)
            except AssertionError:
                continue
            raise AssertionError(f'accepted {problem}')
    return list(cases)


def check_root(root, catalog_archive):
    index = load(root / 'catalog/inventory-receipt.json')
    compiled = load(root / 'catalog/coverage-compiled-release.json')
    raw_catalog = catalog_archive.read_bytes()
    catalog = json.loads(gzip.decompress(raw_catalog))
    assert index['source'] == SOURCE
    assert compiled['subject']['commit'] == SOURCE['commit'] and compiled['subject']['tree'] == SOURCE['tree']
    assert binding(raw_catalog) == index['catalog'] == compiled['inventory']
    assert catalog['summary']['families'] == 15
    assert catalog['summary']['rust_source_files'] == 71 and catalog['summary']['schemas'] == 19
    assert catalog['accepted_module_formats'] == ['0.4', '0.5', '0.6', '0.7', '0.8']
    compiled_paths = {path for crate in compiled['crate_dep_info'].values() for path in crate['files']}
    assert len(compiled_paths) == compiled['observed_compiled_sources'] == 70
    entries = {row['path']: row for row in catalog['source_files']}
    for path in compiled_paths:
        assert path in entries
        assert entries[path]['sha256'] == index['verified_inputs'][path]['sha256']
    assert sorted(entries.keys() - compiled_paths) == compiled['inventory_only']
    for path, owner in index['exact_invocation_owners'].items():
        assert path in compiled_paths and entries[path] == owner
    for crate in compiled['crate_dep_info'].values():
        assert binding((root / 'catalog/release-dep-info' / crate['dep_info']).read_bytes()) == crate['dep_info_binding']
    assert binding((root / 'catalog/locked-release-build.log').read_bytes()) == compiled['locked_release_log']

    provenance = load(root / 'binary-provenance.json')
    evidence = root / 'comparison'
    frozen = load(evidence / 'freeze.json')
    result = load(evidence / 'result.json')
    assert provenance['source'] == frozen['source'] == result['source'] == SOURCE
    assert provenance['baseline']['published_commit'] == frozen['released_baseline'] == result['released_baseline'] == BASELINE
    assert provenance['baseline']['digest'] == 'sha256:' + frozen['executables']['baseline']['sha256']
    assert provenance['candidate'] == frozen['executables']['candidate']
    assert frozen['executables']['baseline'] != frozen['executables']['candidate']
    assert frozen['controller'] == binding((root / 'scripts/corpus.py').read_bytes())
    assert len(frozen["inputs"]) == 507
    assert len(result['rows']) == len(frozen['cases']) == result['number_of_cases'] == 433
    assert len({row['id'] for row in result['rows']}) == 433
    counts = Counter()
    streams = Counter()
    for number, (row, case) in enumerate(zip(result['rows'], frozen['cases'])):
        assert row['id'] == case['id'] and row['family'] == case['family'] and not row['problems']
        assert all(arg in frozen['inputs'] for arg in case['args'] if arg.startswith('tests/fixtures/'))
        assert {arm for arm in row['run']} == {'baseline', 'candidate'}
        check_raw(evidence / f'{number:04}', row['run'])
        counts[row['family']] += 1
        for key in ('side_record', 'replay'):
            streams[key] += key in row['run']['candidate']
    assert dict(counts) == result['by_family']
    assert counts['immutable-archive'] == 106
    assert result['equal_cases'] == 433 and result['problems'] == 0

    normative = root / 'normative'
    gates = load(normative / 'result.json')
    assert gates['source'] == SOURCE
    for arm in ('baseline', 'candidate'):
        for name, record in gates[arm].items():
            assert record['exit'] == 0
            for stream in ('stdout', 'stderr'):
                assert binding((normative / arm / name / stream).read_bytes()) == record[stream]
        assert len(load(normative / arm / 'bindings/stdout')['cases']) == 10
        assert '5 Current cases and 106 immutable archives passed' in (normative / arm / 'resulting_state/stdout').read_text()
    assert len(gates['matching_binding_records']) == 10
    for name, pin in gates['matching_binding_records'].items():
        older = (normative / 'baseline/binding-assets' / name).read_bytes()
        new = (normative / 'candidate/binding-assets' / name).read_bytes()
        assert new == older and binding(new) == pin
    return {'source': SOURCE, 'baseline': provenance['baseline'], 'candidate': provenance['candidate'],
            'catalog': index['catalog'], 'source_count': 71, 'compiled_source_count': 70, 'schema_count': 19,
            'catalog_families': 15, 'frozen_case_inputs': len(frozen['inputs']), 'exact_cli_cases': 433,
            'families': dict(counts), 'generated_replays': streams['replay'],
            'exact_side_records': streams['side_record'], 'independent_binding_records': 10,
            'rejected_controls': controls()}


def verify(archive, catalog):
    if not __debug__:
        raise ValueError('run Python with assertions enabled')
    with tempfile.TemporaryDirectory(prefix='release-conformance-') as name:
        target = Path(name)
        seen = set()
        total = 0
        with tarfile.open(archive, 'r:xz') as packed:
            for member in packed:
                path = Path(member.name)
                assert member.isfile() and not path.is_absolute() and '..' not in path.parts
                assert not PROHIBITED.intersection(path.parts)
                assert member.name not in seen and member.size <= 16 * 1024**2
                seen.add(member.name)
                total += member.size
                assert len(seen) <= 6000 and total <= 128 * 1024**2
                raw = packed.extractfile(member).read()
                assert len(raw) == member.size
                dest = target / path
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(raw)
        return {'archived_files': len(seen), **check_root(target, catalog)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('catalog', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, args.catalog), indent=2))
