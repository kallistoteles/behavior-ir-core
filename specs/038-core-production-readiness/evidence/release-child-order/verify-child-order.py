"""Verify the frozen child-order capture and its independent native expectations."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

EXPECTED = (
    ('edited_before_created', 'DENY', '\n', ['\n', ' ', 'middle', 'z']),
    ('created_before_edited', 'DENY', '\n', ['\n', ' ', 'middle', 'z']),
    ('existing_created_interleaved', 'ALLOW', None, [' ', 'middle', 'u', 'z']),
    ('removal_fallback', 'ALLOW', None, [' ', 'u', 'z']),
    ('later_created_failure', 'DENY', 'u', ['\n', 'middle', 'u', 'z']),
)
EXCLUDED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def verify(archive, index):
    assert binding(archive.read_bytes()) == index['archive']
    with tempfile.TemporaryDirectory(prefix='core-child-order-') as name:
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

        raw_checks = subprocess.check_output([sys.executable, '-B', native / 'check_child_order.py'], timeout=30)
        assert json.loads(raw_checks) == load('child-order-checks.json') == index['checks']
        compiler = load('native-compiler.json')
        assert compiler['subject'] == index['source'] and compiler['compiler']['exit'] == 0
        assert binding((native / 'compiler.log').read_bytes()) == compiler['compiler']['log']
        receipt = load('fixture-receipt.json')
        assert receipt['source'] == index['source'] and receipt['exit'] == 0
        for path, digest in {**receipt['logs'], **receipt['inputs']}.items():
            assert binding((native / path).read_bytes()) == digest

        results = []
        rows = load('child-results.json')['cases']
        for (case, expected, first_id, ids), row in zip(EXPECTED, rows, strict=True):
            assert row['case'] == case and row['first_failure'] == first_id
            assert row['expected_rows'] == ids
            record = row['record']
            assert record['result'] == expected
            trace = [step for step in record['trace'] if step['phase'] == 'constraint_post']
            assert [step['subject'] for step in trace] == [{'entity': 'Cell', 'id': id} for id in ids]
            failures = [step for step in trace if step['outcome'] is False]
            if first_id is None:
                assert not failures and all(step['outcome'] is True for step in trace)
                assert [change['new'] for change in record['changes']] == [3]
                lifecycle = [('create', 'u')]
                if case == 'removal_fallback':
                    lifecycle.append(('remove', 'middle'))
                assert [(event['op'], event['id']) for event in record['lifecycle']] == lifecycle
            else:
                assert len(failures) == 1
                assert failures[0]['subject'] == {'entity': 'Cell', 'id': first_id}
                assert failures[0]['obligation']['name'] == 'positive'
                assert [reason['code'] for reason in record['reasons']] == ['CONSTRAINT_VIOLATED']
                assert not record['changes'] and not record.get('lifecycle')
            results.append({'case': case, 'first_failure': first_id, 'result': expected})

        checks = index['checks']
        return {'source': index['source'], 'normal_blocks': sum(checks['normal_blocks'].values()),
                'rejected_controls': len(checks['rejected_controls']), 'cases': results}


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('run with assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('index', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, json.loads(args.index.read_bytes())), indent=2))
