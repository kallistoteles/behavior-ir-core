"""Verify the proof archive and repeat its projection and fresh kernel checks."""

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


def verify(archive, manifest, lean):
    assert binding(archive.read_bytes()) == manifest['archive']
    seen = set()
    with tempfile.TemporaryDirectory(prefix='core-replay-validation-') as name:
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
        import re
        native = json.loads((target / 'native/validation-native.json').read_bytes())
        assert len(native['controls_rejected']) == 6 and native['compiler_functions'] == 15
        tests = json.loads((target / 'tests/receipts.json').read_bytes())
        assert tests['source'] == manifest['source']
        assert len(tests['exact_replays']) == 2
        for case, receipt in tests['exact_replays'].items():
            assert re.fullmatch(r'[a-z0-9_]+', case)
            raw = (target / 'tests' / (case + '.log')).read_bytes()
            assert binding(raw) == receipt
            assert f'test {case} ... ok'.encode() in raw
        assert binding((target / 'tests/counted_backend.rs').read_bytes()) == tests['support']
        assert binding((target / 'tests/compile.log').read_bytes()) == tests['compile_log']
        raw = (target / 'tests/equivalence.log').read_bytes()
        assert binding(raw) == tests['equivalence_log']
        rows = [json.loads(row) for row in raw.splitlines()]
        assert rows == tests['observations'] and len(rows) == 2
        assert {row['fixture'] for row in rows} == {'proof09-history', 'history-verifier-0.10'}
        for row in rows:
            assert row['equal_to_original_report'] and row['same_record_on_shared_reads']
            assert row['fresh_record_on_default_reads'] and row['repository_unchanged']
            assert row['report']['ok'] and row['report']['checked'] == 1
        compiler = json.loads((target / 'native/native-compiler.json').read_bytes())
        assert compiler['subject'] == manifest['source'] and compiler['compiler']['exit'] == 0
        assert compiler['compiler']['log'] == binding((target / 'native/compiler.log').read_bytes())
        return {'source': manifest['source'], 'compiler_functions': native['compiler_functions'],
                'native_controls': len(native['controls_rejected']), 'native_tests': len(tests['exact_replays']),
                'exact_paired_reports': len(rows), 'kernel': json.loads(checked)}


if __name__ == '__main__':
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--lean', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, json.loads(args.manifest.read_bytes()), args.lean.resolve()), indent=2))
