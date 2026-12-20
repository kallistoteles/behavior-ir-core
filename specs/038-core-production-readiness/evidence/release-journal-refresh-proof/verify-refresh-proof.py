"""Verify the Journal reconstruction proof archive and repeat its projection and fresh kernel checks."""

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
    with tempfile.TemporaryDirectory(prefix='journal-cut-archive-') as name:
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
        projection = json.loads((target / 'projection.json').read_bytes())
        assert projection['source'] == manifest['source']
        assert len(projection['reader']) == 11 and len(projection['start']) == 7 and len(projection['loop']) == 9
        assert len(projection['memory']['product']) == 18 and len(projection['lock']['cacheScope']) == 4
        constructor = json.loads((target / 'constructors/constructor-checks.json').read_bytes())
        assert len(constructor['rejected_controls']) == 4
        return {'source': manifest['source'], 'reader_routes': len(projection['reader']),
                'origin_routes': len(projection['start']), 'loop_routes_per_entry': len(projection['loop']),
                'memory_product_cases': len(projection['memory']['product']),
                'constructor_controls': len(constructor['rejected_controls']), 'kernel': json.loads(checked)}


if __name__ == '__main__':
    assert __debug__
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--lean', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(args.archive, json.loads(args.manifest.read_bytes()), args.lean.resolve()), indent=2))
