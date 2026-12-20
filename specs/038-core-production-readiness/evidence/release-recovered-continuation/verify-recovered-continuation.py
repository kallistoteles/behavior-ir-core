"""Verify the frozen recovery composition archive and replay its four Lean roots."""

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


def verify(archive, index, lean):
    assert binding(archive.read_bytes()) == index['archive']
    with tempfile.TemporaryDirectory(prefix='core-recovered-continuation-') as name:
        target = Path(name)
        seen = set()
        with tarfile.open(archive, 'r:xz') as packed:
            for member in packed:
                path = Path(member.name)
                assert member.isfile() and path.parts[0] == 'captures' and not EXCLUDED.intersection(path.parts)
                assert not path.is_absolute() and '..' not in path.parts
                assert member.name not in seen and member.name in index['files'] and member.size <= 64 * 1024**2
                data = packed.extractfile(member).read()
                assert binding(data) == index['files'][member.name]
                seen.add(member.name)
                destination = target / path
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(data)
        assert seen == index['files'].keys()
        captures = target / 'captures'
        for origin, paths in index['capture_inputs'].items():
            earlier = json.loads((captures / (origin + '-evidence.json')).read_bytes())
            assert earlier['source'] == index['composition']['source']
            for path in paths:
                assert binding((captures / path).read_bytes()) == earlier['files'][path]
        assert json.loads((captures / 'composition.json').read_bytes()) == index['composition']
        assert json.loads((captures / 'kernel-replay.json').read_bytes()) == index['kernel']
        result = subprocess.check_output(
            [sys.executable, '-B', captures / 'reproduce.py', '--lean', lean], timeout=220)
        assert json.loads(result) == index['kernel']
        return {'archive_members': len(seen), 'composition': index['composition'], 'kernel': index['kernel']}


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('run with assertions enabled')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('index', type=Path)
    parser.add_argument('--lean', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, json.loads(args.index.read_bytes()), args.lean.resolve()), indent=2))
