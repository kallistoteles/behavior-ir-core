"""Reproduce the compiled standalone read projection and check its Lean proofs."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile

SOURCE = {'commit': '42003d56d72d38ef83177634b52a956372626cd4',
          'tree': '919aa091db78e3a2331f121c0ccd27f77c0e8010'}
EXCLUDED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}
SUITES = {'read_wire', 'read_admission', 'read_eval', 'read_goldens', 'read_replay'}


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
            assert member.size == manifest['files'][member.name]['bytes'] <= 1024**2
            raw = packed.extractfile(member).read()
            assert binding(raw) == manifest['files'][member.name]
            seen.add(member.name)
            path = directory / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
    assert seen == manifest['files'].keys()


def compiler_check(native):
    compiler = load(native / 'core-compiler.json')
    control = load(native / 'wrong-read-version-compiler.json')
    extraction = load(native / 'extraction.json')
    for prefix, receipt in (('standalone-read', compiler), ('wrong-read-version', control)):
        assert receipt['subject'] == SOURCE and receipt['compiler']['exit'] == 0
        log = 'core-compiler.log' if prefix == 'standalone-read' else 'wrong-read-version.log'
        assert receipt['compiler']['log'] == binding((native / log).read_bytes())
        assert extraction[prefix]['full'] == receipt['intermediate']
        assert extraction[prefix]['selected'] == binding((native / f'{prefix}-native.ir.txt').read_bytes())
    assert control['changed_subject'] != SOURCE
    patch = (native / 'wrong-read-version.patch').read_bytes()
    assert control['patch'] == binding(patch)
    assert [line for line in patch.splitlines() if line.startswith((b'+', b'-'))
            and not line.startswith((b'+++', b'---'))] == [
        b'-        Value::String(v) if v == IR_VERSION_READS => {}',
        b'+        Value::String(v) if v == IR_VERSION_COMMANDS => {}',
    ]


def test_check(target):
    test_dir = target / 'tests'
    receipts = load(test_dir / 'receipts.json')
    release = load(test_dir / 'release-status.json')
    assert release['source'] == receipts['source'] == SOURCE and release['status'] == 'passed'
    assert set(row['suite'] for row in receipts['suite_results']) == SUITES
    total = 0
    for row in receipts['suite_results']:
        assert row['exit'] == 0
        raw = (test_dir / (row['suite'] + '.log')).read_bytes()
        assert row['log'] == binding(raw)
        count, = re.findall(rb'test result: ok\. (\d+) passed; 0 failed; 0 ignored;', raw)
        assert int(count) == row['passed']
        total += row['passed']
    assert total == receipts['total_passed'] == 30
    return total


def verify(archive, manifest, lean):
    assert manifest['source'] == SOURCE and binding(archive.read_bytes()) == manifest['archive']
    with tempfile.TemporaryDirectory(prefix='core-standalone-read-audit-') as name:
        target = Path(name)
        extract(archive, manifest, target)
        compiler_check(target / 'native')
        total = test_check(target)
        checked = subprocess.check_output([sys.executable, '-B', target / 'reproduce.py',
                                           '--lean', lean, '--report', target / 'reproduced.json'],
                                          timeout=150, text=True)
        assert json.loads(checked) == load(target / 'kernel-results.json') == manifest['kernel']
        return {'source': SOURCE, 'passed_native_tests': total, 'kernel': json.loads(checked)}


if __name__ == '__main__':
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--lean', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, load(args.manifest), args.lean.resolve()), indent=2))
