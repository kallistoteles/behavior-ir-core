"""Verify the frozen Core release run and its four qualified package bindings."""

from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parent
EXPECTED = {
    'behavior-0.16.0-x86_64-linux-musl': '98c4982c45909e67a53729183a385c644bc72a8403168a778dafde8e3878bb25',
    'behavior-conformance-0.16.0.tar.gz': '90e4e8eaa4cf650ad896920fa9e34bc19a0f60eb690fed457fb4055962808b3d',
    'release-manifest.json': 'e2a0f6e8bf68fdb684f672ee6a097d66449bf938e266ee13c9f51708ec2d9d7a',
}
STEPS = ('1 gates', '2 reproducible', '3 version', '4 clean run', '5 conformance')


def digest(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def verify(receipt, raw_log, checksums, manifest):
    prior = runpy.run_path(str(ROOT / 'verify-quality.py'))
    assert receipt['source'] == prior['SOURCE']
    assert receipt['status'] == 'passed' and receipt['exit'] == 0 and receipt['stop'] is None
    assert receipt['unchanged_source'] is True and receipt['empty_build_directories'] is True
    assert receipt['matches_qualified_checksums'] is True
    assert receipt['argv'][:3] == ['nix', 'develop', '--offline']
    assert '--no-write-lock-file' in receipt['argv']
    assert receipt['environment']['CARGO_NET_OFFLINE'] == 'true'
    assert receipt['log'] == digest(raw_log)
    assert 0 < receipt['max_workspace_bytes'] <= receipt['limits']['workspace_bytes']
    lines = raw_log.decode().splitlines()
    assert tuple(line.removeprefix('release-check: step ') for line in lines if line.startswith(
        'release-check: step ')) == STEPS
    subject = receipt['source']
    start = lines.index(f"source tree {subject['tree']}")
    finish = lines.index('gates: OK', start)
    canonical = '\n'.join(line for line in lines[start:finish + 1] if not line.startswith('release-check:'))
    gates = prior['canonical_counts'](canonical)
    assert receipt['gates'] == gates
    assert lines.count('slow_release_build: OK') == 1
    assert sum(line.startswith('release-check: OK (') for line in lines) == 1
    expected_raw = ''.join(f'{value}  {name}\n' for name, value in EXPECTED.items()).encode()
    assert checksums == expected_raw
    artifacts = receipt['artifacts']
    assert set(artifacts) == {*EXPECTED, 'SHA256SUMS'}
    assert artifacts['SHA256SUMS'] == digest(checksums)
    assert artifacts['release-manifest.json'] == digest(manifest)
    for name, digest_hex in EXPECTED.items():
        assert artifacts[name]['bytes'] > 0 and artifacts[name]['sha256'] == digest_hex
        assert lines.count(name + ': OK') == 1
    product = json.loads(manifest)
    assert product['commit'] == subject['commit'] and product['release'] == '0.16.0'
    assert product['versions']['engine'] == product['release']
    return {'source': subject, 'canonical_gates': len(gates), 'release_steps': len(STEPS),
            'workspace_tests': gates['cargo test']['passed'], 'consumer_tests': gates['external consumer']['passed'],
            'qualified_files_identical': len(artifacts), 'duration_seconds': round(receipt['elapsed_seconds'], 1)}


if __name__ == '__main__':
    assert __debug__
    receipt, log, checksums, manifest = (Path(arg).read_bytes() for arg in sys.argv[1:])
    print(json.dumps(verify(json.loads(receipt), log, checksums, manifest), indent=2))
