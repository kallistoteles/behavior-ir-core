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
    with tempfile.TemporaryDirectory(prefix='core-admission-dispatch-') as name:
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
        native = json.loads((target / 'native/admission-native.json').read_bytes())
        assert len(native['controls_rejected']) == 7 and native['compiler_functions'] == 8
        tests = json.loads((target / 'tests/receipts.json').read_bytes())
        assert tests['source'] == manifest['source']
        assert len(tests['tests']) == 19
        for case, receipt in tests['tests'].items():
            assert re.fullmatch(r'[a-z0-9_]+', case) and receipt['exit'] == 0
            raw = (target / 'tests' / (case + '.log')).read_bytes()
            assert binding(raw) == receipt['log']
            assert f'test {case} ... ok'.encode() in raw
        compiler = json.loads((target / 'native/core-compiler.json').read_bytes())
        assert compiler['subject'] == manifest['source'] and compiler['compiler']['exit'] == 0
        assert compiler['compiler']['log'] == binding((target / 'native/core-compiler.log').read_bytes())
        control = json.loads((target / 'native/wrong-version-compiler.json').read_bytes())
        assert control['subject'] == manifest['source'] and control['compiler']['exit'] == 0
        assert control['changed_subject'] != control['subject'] and control['intermediate']['bytes'] > 0
        assert control['compiler']['log'] == binding((target / 'native/wrong-version.log').read_bytes())
        patch = (target / 'native/wrong-version.patch').read_bytes()
        assert control['patch'] == binding(patch)
        assert [line for line in patch.splitlines() if line.startswith((b'+', b'-'))
                and not line.startswith((b'+++', b'---'))] == [
            b'-pub const IR_VERSION_COMMANDS: &str = "0.8";',
            b'+pub const IR_VERSION_COMMANDS: &str = "0.9";',
        ]
        return {'source': manifest['source'], 'compiler_functions': native['compiler_functions'],
                'native_controls': len(native['controls_rejected']), 'native_tests': len(tests['tests']),
                'fresh_versions': list(native['profiles']), 'kernel': json.loads(checked)}


if __name__ == '__main__':
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--lean', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, json.loads(args.manifest.read_bytes()), args.lean.resolve()), indent=2))
