"""Losslessly retain one exact closed 071 manifest before reclaiming its raw copy."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import resource
import stat
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from source_manifest import verify
from publication073 import git

assert not guarded(P / 'active-tree.json').exists()
resource.setrlimit(resource.RLIMIT_CPU, (15, 15))
resource.setrlimit(resource.RLIMIT_AS, (256 * 1024**2, 256 * 1024**2))
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
quality = json.loads(read(F / 'evidence/current-native-quality-019.json'))
verify(R, F / 'evidence', quality['files_manifest'])
work = guarded(P / 'performance-space074001')
work.mkdir(mode=0o700, exist_ok=False)
source = guarded(F / 'evidence/evaluation-dispatch-071/manifest.json')
target = guarded(source.with_suffix('.json.gz'))
raw = read(source)
info = source.lstat()
assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1
base = '25fe1d406309df6caab05706de620c978ad5dadc'
relative = str(source.relative_to(R))
assert git(['rev-parse', 'HEAD']).decode().strip() == base
assert git(['show', base + ':' + relative]) == raw
encoded = gzip.compress(raw, compresslevel=1, mtime=0)
assert len(encoded) < 800_000 and gzip.decompress(encoded) == raw
vfs = os.statvfs(F)
assert vfs.f_bavail * vfs.f_frsize - len(encoded) - 128 * 1024 >= 4009754624
sha = lambda b: hashlib.sha256(b).hexdigest()
plan = dict(format='core038.closed-manifest-preservation.v1', source=relative,
            source_commit=base, source_bytes=len(raw), source_sha256=sha(raw),
            source_mode=stat.S_IMODE(info.st_mode), source_inode=info.st_ino,
            source_uid=info.st_uid, source_gid=info.st_gid,
            gzip_path=str(target.relative_to(R)), gzip_bytes=len(encoded),
            gzip_sha256=sha(encoded), native_source_manifest=quality['files_manifest'],
            restore_before_historical_raw_only_consumers=True,
            protected_artifact_access=False)
for path, data in [(work / 'controller.py', read(Path(__file__))),
                   (work / 'plan.json', (json.dumps(plan, indent=2) + '\n').encode()),
                   (work / 'manifest.json', raw), (target, encoded)]:
    with guarded(path).open('xb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
for directory in [work, target.parent]:
    fd = os.open(guarded(directory), os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
assert gzip.decompress(read(target)) == read(work / 'manifest.json') == read(source) == raw
assert source.lstat().st_ino == info.st_ino
source.unlink()
fd = os.open(target.parent, os.O_RDONLY | os.O_DIRECTORY)
try:
    os.fsync(fd)
finally:
    os.close(fd)
verify(R, F / 'evidence', quality['files_manifest'])
plan.update(all_original_bytes_preserved=True, net_raw_bytes_reclaimed=len(raw)-len(encoded))
guarded(F / 'evidence/performance-space-074.json').write_text(json.dumps(plan, indent=2) + '\n')
guarded(target.parent / 'RESTORE-MANIFEST-074.md').write_text(
    '# Retained complete manifest\n\n'
    '`manifest.json.gz` is the complete, unchanged standard-gzip encoding of the former '
    '`manifest.json`. Before historical raw-only consumers, decode to the original path '
    'and verify its complete bytes/SHA/mode against `../performance-space-074.json`. '
    'The exact raw document is also retained in commit `' + base + '` and privately.\n')
print(json.dumps(plan, sort_keys=True))
