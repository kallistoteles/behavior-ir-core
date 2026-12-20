"""Verify the frozen action-order capture and its independent native expectations."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

EXPECTED = (
    ('swap', 'ALLOW', None),
    ('precondition', 'DENY', 'precondition'),
    ('intermediate_overflow', 'ERROR', 'effect'),
    ('command_payload', 'ERROR', 'command_payload'),
    ('postcondition', 'DENY', 'postcondition'),
    ('child_constraint', 'DENY', 'constraint_post'),
    ('global_invariant', 'DENY', 'invariant_global'),
)
EXCLUDED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def verify(archive, index):
    assert binding(archive.read_bytes()) == index['archive']
    with tempfile.TemporaryDirectory(prefix='core-action-order-') as name:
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

        raw_checks = subprocess.check_output([sys.executable, '-B', native / 'check_action_order.py'], timeout=30)
        assert json.loads(raw_checks) == load('action-order-checks.json') == index['checks']
        compiler = load('native-compiler.json')
        assert compiler['subject'] == index['source'] and compiler['compiler']['exit'] == 0
        assert binding((native / 'compiler.log').read_bytes()) == compiler['compiler']['log']
        receipt = load('fixture-receipt.json')
        assert receipt['source'] == index['source'] and receipt['exit'] == 0
        for path, digest in {**receipt['logs'], **receipt['inputs']}.items():
            assert binding((native / path).read_bytes()) == digest

        results = []
        for (case, expected, phase), row in zip(EXPECTED, load('action-results.json')['cases'], strict=True):
            assert row['case'] == case and row['first_failure'] == phase
            record = row['record']
            assert record['result'] == expected
            first = next((step for step in record['trace'] if step['outcome'] is False
                          or isinstance(step['outcome'], dict) and 'error' in step['outcome']), None)
            assert (None if first is None else first['phase']) == phase
            if case == 'swap':
                assert [(change['field'], change['old'], change['new']) for change in record['changes']] == [
                    ('x', 4, 9), ('y', 9, 4)]
                assert record['commands']['intents'][0]['payload'] == {'old_x': 4}
            else:
                assert len(record['reasons']) == 1 and not record['changes'] and not record['commands']['intents']
                assert not record.get('lifecycle')
            if case == 'intermediate_overflow':
                error = first['outcome']['error']
                assert error['code'] == 'NUMERIC_OVERFLOW'
                assert [operand['value'] for operand in error['operands']] == [2**63 - 1, 1]
                assert [step['phase'] for step in record['trace']].count('effect') == 2
            results.append({'case': case, 'first_failure': phase, 'result': expected})

        tests = load('tests/test-receipts.json')
        assert tests['source'] == index['source'] and tests['total_pass'] == 17
        assert set(tests['tests']) == {'resulting_state_order', 'command_evaluation'}
        for label, result in tests['tests'].items():
            assert result['run']['exit'] == 0 and result['passed'] > 0 and result['ignored'] == 0
            assert binding((native / f'tests/{label}.log').read_bytes()) == result['run']['log']
        checks = index['checks']
        return {'source': index['source'], 'normal_blocks': checks['reachable_normal_blocks'],
                'rejected_controls': len(checks['rejected_controls']), 'cases': results,
                'targeted_native_tests_passed': tests['total_pass']}


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('run with assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('index', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, json.loads(args.index.read_bytes())), indent=2))
