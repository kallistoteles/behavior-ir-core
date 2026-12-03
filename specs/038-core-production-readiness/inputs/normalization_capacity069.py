"""Reclaim a closed065 raw measurement only after full archived-byte verification."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import resource
import stat
import subprocess
import sys
import tarfile
R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed
from retention_io068 import sync_retained
resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2, 512 * 1024**2))
assert not guarded(P / 'active-tree.json').exists()
GIT = '/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git'
BASE = 'cd356a8d48f6bb13e1f8ef345956ea1cc818020b'
sha = lambda raw: hashlib.sha256(raw).hexdigest()
S = guarded(P / 'normalization-capacity069001')
archive = guarded(P / 'shared-record-retention065002/inputs.tar.xz')
manifestPath = guarded(archive.parent / 'manifest.json')
manifestRaw = read(manifestPath)
manifest = json.loads(manifestRaw)
rawArchive = read(archive)
assert (len(rawArchive), sha(rawArchive)) == (13713072, '352ba80d6d0f11a11f823c7ed842ced9ab566db8cd996de506b5e5d0b4b42b41')
assert (len(rawArchive), sha(rawArchive)) == (manifest['archive_bytes'], manifest['archive_sha256'])
relative = 'specs/038-core-production-readiness/evidence/shared-record-pilot-065/'
assert rawArchive == subprocess.check_output([GIT, 'show', BASE + ':' + relative + 'inputs.tar.xz'], cwd=R, timeout=30)
encoded = subprocess.check_output([GIT, 'show', BASE + ':' + relative + 'manifest.json.gz'], cwd=R, timeout=30)
with gzip.GzipFile(fileobj=io.BytesIO(encoded)) as stream:
    assert stream.read(32 * 1024**2 + 1) == manifestRaw
for name in ['shared-record-endpoint-prepare001', 'shared-record-endpoint-build001', 'shared-record-endpoint-compare001']:
    receipt, after = [json.loads(read(F / 'evidence' / rel)) for rel in
        [name + '/receipt.json', name + '-source-after.json']]
    require_closed(receipt, after, {0})
root = guarded(P / 'tmp/shared-record065-candidate-n256-h8')
rows = [dict(row) for row in manifest['entries'] if row['path'].startswith(str(root) + '/')]
assert len(rows) == 422 and sum(row['bytes'] for row in rows) == 77028386
actual, dirs = [], []
def walk(path):
    if any(part in {'parameters.bin', 'compression_prover_key.bin', 'core.mir'} for part in path.parts):
        raise ValueError('ProtectedCapacityPath')
    path = guarded(path); info = path.lstat()
    assert info.st_uid == os.getuid() and not stat.S_ISLNK(info.st_mode)
    if stat.S_ISDIR(info.st_mode):
        dirs.append(path)
        for child in sorted(path.iterdir()):
            walk(child)
    else:
        assert stat.S_ISREG(info.st_mode) and info.st_nlink == 1
        actual.append(str(path))
walk(root)
assert set(actual) == {row['path'] for row in rows}
with tarfile.open(archive, 'r:xz') as tar:
    for row in rows:
        assert not row.get('transport')
        path = guarded(Path(row['path'])); info = path.lstat()
        original = read(path)
        assert (len(original), sha(original)) == (row['bytes'], row['sha256'])
        member = tar.getmember(row['archive_member'])
        assert member.isfile() and member.size == row['bytes']
        with tar.extractfile(member) as stream:
            assert stream.read(32 * 1024**2 + 1) == original
        row.update(uid=info.st_uid, gid=info.st_gid, inode=info.st_ino, device=info.st_dev,
            atime_ns=info.st_atime_ns, mtime_ns=info.st_mtime_ns)
        assert stat.S_IMODE(info.st_mode) == row['mode']
S.mkdir(mode=0o700, exist_ok=False)
guarded(S / 'controller.py').write_bytes(read(Path(__file__)))
plan = dict(format='core038.normalization-capacity069.v1', root=str(root), files=rows,
    archive=str(archive), archive_sha256=sha(rawArchive), published_commit=BASE,
    published_archive=relative + 'inputs.tar.xz', complete_manifest_sha256=sha(manifestRaw),
    original_result='Closed065 diagnostic measurement; no acceptance or scope changes.',
    restoration='Restore every complete archive member to its indexed raw path in staging; verify bytes/SHA/mode/owner and recorded timestamps before historical raw-only consumers. Directories remain. Full bytes also remain in the exact published Git object.',
    validation_acceptance=False, whole_product_complete=False)
guarded(S / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
sync_retained([archive, manifestPath, S / 'controller.py', S / 'plan.json'], [archive.parent, archive.parent.parent, S, S.parent])
for row in rows:
    path = guarded(Path(row['path'])); info = path.lstat()
    assert info.st_ino == row['inode'] and info.st_nlink == 1 and sha(read(path)) == row['sha256']
    path.unlink()
for directory in sorted(dirs, key=lambda x: len(x.parts), reverse=True):
    fd = os.open(directory, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
result = dict(format=plan['format'], files=len(rows), bytes_reclaimed=sum(row['bytes'] for row in rows),
    archive_sha256=sha(rawArchive), plan_sha256=sha(read(S / 'plan.json')),
    controller_sha256=sha(read(Path(__file__))), complete_original_bytes_preserved=True,
    validation_acceptance=False, whole_product_complete=False)
guarded(S / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
guarded(F / 'evidence/normalization-capacity069001.json').write_bytes(read(S / 'result.json'))
sync_retained([S / 'result.json', F / 'evidence/normalization-capacity069001.json'], [S, S.parent, F / 'evidence'])
print(json.dumps(result))
