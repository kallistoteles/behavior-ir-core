"""Verify the proof archive and repeat its projection and fresh kernel checks."""

import argparse
from hashlib import sha256
import json
import re
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

EXCLUDED = {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'feature-before038.json', 'protected-source'}


def binding(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def verify(archive, manifest, lean):
    assert binding(archive.read_bytes()) == manifest['archive']
    seen = set()
    with tempfile.TemporaryDirectory(prefix='core-snapshot-verification-') as name:
        target = Path(name)
        with tarfile.open(archive, 'r:xz') as packed:
            for member in packed:
                relative = Path(member.name)
                assert member.isfile() and not relative.is_absolute() and '..' not in relative.parts
                assert not EXCLUDED.intersection(relative.parts)
                assert member.name not in seen and member.name in manifest['files']
                assert member.size == manifest['files'][member.name]['bytes'] <= 8 * 1024**2
                raw = packed.extractfile(member).read()
                assert binding(raw) == manifest['files'][member.name]
                seen.add(member.name)
                path = target / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
        assert seen == manifest['files'].keys()
        checked = subprocess.check_output([sys.executable, '-B', target / 'reproduce.py',
                                           '--lean', lean, '--report', target / 'reproduced.json'],
                                          timeout=180, text=True)
        assert json.loads(checked) == json.loads((target / 'kernel-results.json').read_bytes()) == manifest['kernel']
        native = json.loads((target / 'native/snapshot-native.json').read_bytes())
        assert len(native['controls_rejected']) == 7 and native['compiler_functions'] == 7
        tests = json.loads((target / 'tests/receipts.json').read_bytes())
        assert tests['source'] == manifest['source']
        assert len(tests['tests']) == 5
        for case, receipt in tests['tests'].items():
            assert re.fullmatch(r'[a-z0-9_]+', case) and receipt['exit'] == 0
            raw = (target / 'tests' / (case + '.log')).read_bytes()
            assert binding(raw) == receipt['log']
            assert f'test {case} ... ok'.encode() in raw
        probe = json.loads((target / 'tests/probe-receipts.json').read_bytes())
        assert probe['source'] == manifest['source']
        assert probe['support'] == binding((target / 'tests/counted_backend.rs').read_bytes())
        assert probe['compile_log'] == binding((target / 'tests/compile.log').read_bytes())
        log = (target / 'tests/archived_snapshots.log').read_bytes()
        assert probe['snapshot_log'] == binding(log)
        observations = [json.loads(row) for row in log.splitlines()]
        assert observations == probe['observations']
        assert [row['fixture'] for row in observations] == ['proof09-history', 'history-verifier-0.10']
        assert set(probe['inputs']) == {row['fixture'] for row in observations}
        for row in observations:
            assert row['schema_positions'] == [0, 1]
            assert row['original_replay_report'] is True and row['repository_unchanged'] is True
            assert len(row['snapshots']) == 2
            for position, snapshot in enumerate(row['snapshots']):
                assert snapshot['position'] == position and snapshot['original_versions'] > 0
                report = snapshot['report']
                assert report['kind'] == 'snapshot' and report['ok'] is True
                assert report['from'] == report['to'] and report['from']['position'] == position
        compiler = json.loads((target / 'native/native-compiler.json').read_bytes())
        assert compiler['subject'] == manifest['source'] and compiler['compiler']['exit'] == 0
        assert compiler['compiler']['log'] == binding((target / 'native/compiler.log').read_bytes())
        return {'source': manifest['source'], 'compiler_functions': native['compiler_functions'],
                'native_controls': len(native['controls_rejected']), 'native_tests': len(tests['tests']),
                'original_migration_archives': len(observations), 'kernel': json.loads(checked)}


if __name__ == '__main__':
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--lean', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, json.loads(args.manifest.read_bytes()), args.lean.resolve()), indent=2))
