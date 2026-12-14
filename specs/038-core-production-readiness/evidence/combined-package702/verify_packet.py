"""Verify the combined source and static package reproduction receipts."""

import hashlib
import io
import json
import re
from math import ceil
from pathlib import Path
from statistics import median
import tarfile

FORMAT = "core038.combined-package702.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage702.tar.xz.part{slot:02d}"
        piece = (folder / item["name"]).read_bytes()
        assert 0 < len(piece) <= 90000 and binding(piece) == item["binding"]
        pieces.append(piece)
    archive = b"".join(pieces)
    assert binding(archive) == index["archive"] and len(archive) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as tar:
        for member in tar:
            path = Path(member.name)
            assert not path.is_absolute() and ".." not in path.parts and not DENIED.intersection(path.parts)
            assert member.isfile() and member.name not in files and member.size <= 16 * 1024**2
            files[member.name] = data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files




def verify(folder):
    files = load_bytes(folder)

    def record(name):
        return json.loads(files[name])

    previous = record('qualification/remote-readback.json')
    assert previous['commit'] == '8d01fb22c9ab56a1347b74b3923859446001e636'
    index = record('qualification/archive-index.json')['files']
    for name in ('canonical/subject.json', 'canonical/canonical-result.json', 'resident/audit.json',
                 'qualification/resident-independent-audit.json', 'first-package/package.json', 'first-package/release-check.log'):
        assert index[name] == binding(files[name])
    assert index['recovery/result.json'] == binding(files['qualification/recovery-result.json'])
    subject = record('canonical/subject.json')
    assert (subject['commit'], subject['tree']) == ('ffd7a12c0109676da6ffe57bc94e182c9dc98901', '6913f619654afcaf8783ce6852f19f547fb37020')
    source = {key: subject[key] for key in ('commit', 'tree')}
    quality = record('canonical/canonical-result.json')
    resident = record('resident/audit.json')
    recovery = record('qualification/recovery-result.json')['reports']['candidate']
    assert quality['subject'] == subject and len(quality['steps']) == 13 and quality['receipt']['exit'] == 0
    assert quality['receipt'] == record('qualification/quality-verification.json')['pass']['receipt']
    assert resident['source'] == recovery['source'] == source
    assert resident['calculated_passes'] == resident['measured_trials'] == 5
    assert recovery['exit_codes'] == {'86': 72, '87': 4}
    assert {name: row['passed'] for name, row in recovery['tests'].items()} == {'process': 9, 'journal': 28}

    package = 'package/receipts/'
    first = record('first-package/package.json')
    boundary = record(package + 'shallow-boundary.json')
    assert boundary['subject'] == subject == record('package/subject.json')
    assert first['status'] == 'finished' and first['exit'] == 1 and boundary['first_exit'] == first
    failure_log = files['first-package/release-check.log']
    assert b'Failed to traverse parents of commit' in failure_log
    assert binding(failure_log)['sha256'] == boundary['first_release_check_sha256']
    assert boundary['arms']['source-a'] == boundary['arms']['source-b']
    assert boundary['arms']['source-a']['shallow'] and boundary['arms']['source-a']['commit'] == subject['commit']
    assert boundary['arms']['source-a']['tree'] == subject['tree']
    timestamp = boundary['arms']['source-a']['source_date_epoch']
    receipt = record(package + 'package.json')
    profile = record('package/profile.json')
    audit = record(package + 'independent-package-audit.json')
    build = record(package + 'package-result.json')
    assert (build['source'], build['tree'], build['quality_commit']) == (subject['commit'], subject['tree'], subject['commit'])
    assert profile['tree'] == subject['tree'] and profile['commit'] == subject['commit']
    assert build['network'] == 'isolated' and build['release_check'] == 'pass' and build['independent_release_build'] == 'byte-identical'
    assert audit['source'] == subject and audit['source_date_epoch'] == timestamp and audit['package_receipt'] == receipt
    assert receipt['status'] == 'finished' and (receipt['exit'], receipt['stop']) == (0, None)
    assert receipt['wall_seconds'] <= profile['package_wall_seconds'] and receipt['max_sampled_bytes'] <= profile['owned_limit_bytes']
    assert audit['version'] == build['version'] == '0.16.0'
    assert audit['arms']['a'] == audit['arms']['b'] == build['assets']
    assets = audit['arms']['a']
    for name in ('release-manifest.json', 'SHA256SUMS'):
        data = (folder / name).read_bytes()
        assert data == files['package/out/a/' + name] == files['package/out/b/' + name]
        assert assets[name] == binding(data)
    manifest = record('package/out/a/release-manifest.json')
    assert manifest['commit'] == subject['commit'] and manifest['release'] == audit['version']
    checksums = files['package/out/a/SHA256SUMS'].decode().splitlines()
    assert len(checksums) == len(assets) - 1
    assert set(checksums) == {f"{row['sha256']}  {name}" for name, row in assets.items() if name != 'SHA256SUMS'}
    assert {row['file']: row['sha256'] for row in manifest['artifacts']} == {
        name: row['sha256'] for name, row in assets.items() if name.startswith('behavior')
    }
    elf = audit['elf']
    assert elf['machine'] == 62 and elf['program_headers'] > 0 and elf['interpreter'] is None and not elf['needed_libraries']
    packaged = audit['archive_member_manifest']
    assert audit['archive_member_count'] == len(packaged) == 1192
    for name, item in packaged.items():
        path = Path(name)
        assert not path.is_absolute() and '..' not in path.parts and not DENIED.intersection(path.parts)
        assert (name == 'README.md' or name.startswith(('schema/', 'tests/fixtures/')))
        assert item['bytes'] >= 0 and re.fullmatch(r'[0-9a-f]{64}', item['sha256'])
    released = files[package + 'release-check.log'].decode()
    assert 'slow_release_build: OK' in released and 'release-check: OK' in released
    [products] = [json.loads(line)['cases'] for line in released.splitlines() if line.startswith('{"cases":')]
    assert products == audit['conformance'] and len(products) == len({row['id'] for row in products}) == 10
    assert 'release-build:' in files[package + 'independent-release-build.log'].decode()
    print('Verified two byte-identical static builds, 1,192 packaged source files and ten conformance outcomes.')


if __name__ == '__main__':
    verify(Path(__file__).resolve().parent)
