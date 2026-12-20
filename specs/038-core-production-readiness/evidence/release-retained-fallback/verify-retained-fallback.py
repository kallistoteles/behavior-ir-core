"""Check the frozen fallback evidence and replay the compiled guard checks."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

EXCLUDED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def verify(archive, index):
    assert binding(archive.read_bytes()) == index['archive']
    with tempfile.TemporaryDirectory(prefix='core-fallback-') as name:
        target = Path(name)
        seen = set()
        with tarfile.open(archive, 'r:xz') as packed:
            for member in packed:
                relative = Path(member.name)
                assert member.isfile() and relative.parts[0] == 'native'
                assert not relative.is_absolute() and '..' not in relative.parts
                assert not EXCLUDED.intersection(relative.parts)
                assert member.name not in seen and member.name in index['files'] and member.size <= 2 * 1024**2
                raw = packed.extractfile(member).read()
                assert binding(raw) == index['files'][member.name]
                seen.add(member.name)
                path = target / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
        assert seen == index['files'].keys()
        native = target / 'native'

        def load(file):
            return json.loads((native / file).read_bytes())

        report = subprocess.check_output([sys.executable, '-B', native / 'check_fallback.py'], timeout=30)
        assert json.loads(report) == load('fallback-checks.json') == index['checks']
        for crate in ('core', 'store'):
            capture = load(crate + '-compiler.json')
            assert capture['subject'] == index['source'] and capture['compiler']['exit'] == 0
            assert binding((native / (crate + '-compiler.log')).read_bytes()) == capture['compiler']['log']
        evidence = load('fixture-receipt.json')
        assert evidence['source'] == index['source'] and evidence['exit'] == 0
        for path, digest in {**evidence['logs'], **evidence['inputs']}.items():
            assert binding((native / path).read_bytes()) == digest
        sample = load('history-facts.json')
        assert sample['original']['result'] == 'ALLOW'
        assert sample['original']['lifecycle'][0]['op'] == 'create'
        assert [row['case'] for row in sample['cases']] == ['unused', 'already_used', 'unavailable']
        for row in sample['cases']:
            assert row['used_reads'] == [1, 1, 1]
            assert row['result']['match'] == (row['case'] == 'unused')
        assert 'used: record has false, replay has true' in sample['cases'][1]['result']['error']
        assert 'replay has nothing' in sample['cases'][2]['result']['error']
        tests = load('tests/test-receipts.json')
        assert tests['source'] == index['source'] and tests['total_pass'] == 2
        assert set(tests['tests']) == {'borrowed_replay', 'unsupported_carry'}
        for label, result in tests['tests'].items():
            assert result['run']['exit'] == 0 and result['passed'] == 1 and result['ignored'] == 0
            assert binding((native / f'tests/{label}.log').read_bytes()) == result['run']['log']
        return {'source': index['source'], 'normal_blocks': index['checks']['normal_blocks'],
                'rejected_controls': len(index['checks']['rejected_controls']), 'history_fact_cases': sample['cases'],
                'targeted_native_tests_passed': tests['total_pass']}


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('run with assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('index', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, json.loads(args.index.read_bytes())), indent=2))
