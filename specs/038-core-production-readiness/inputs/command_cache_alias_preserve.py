"""Preserve two explicitly qualified closed build-library alias groups."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed

assert not guarded(P / 'active-tree.json').exists()
require_closed(json.loads(read(F / 'evidence/command-scalar-smoke002/receipt.json')),
               json.loads(read(F / 'evidence/command-scalar-smoke002-source-after.json')), {0})
GROUPS = [
    ['target/debug/libbehavior_verify.rlib', 'target/debug/deps/libbehavior_verify-05e60161a5528821.rlib'],
    ['target/debug/libbehavior_store.rlib', 'target/debug/deps/libbehavior_store-50a64e6aa9c6a95b.rlib'],
]
sha = lambda raw: hashlib.sha256(raw).hexdigest()
stage = guarded(P / 'command-cache-alias-preservation058001')
stage.mkdir(mode=0o700, exist_ok=False)
guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
rows = []
for index, paths in enumerate(GROUPS):
    metadata, raws = [], []
    for relative in paths:
        assert '3c84244afc5e1a4f' not in relative
        path = guarded(P / relative)
        m = path.lstat()
        assert stat.S_ISREG(m.st_mode) and m.st_uid == os.getuid() and m.st_nlink == len(paths)
        raw = read(path)
        metadata.append(dict(path=relative, bytes=len(raw), sha256=sha(raw), inode=m.st_ino,
            device=m.st_dev, mode=stat.S_IMODE(m.st_mode), uid=m.st_uid, gid=m.st_gid,
            atime_ns=m.st_atime_ns, mtime_ns=m.st_mtime_ns))
        raws.append(raw)
    assert raws[0] == raws[1] and metadata[0]['inode'] == metadata[1]['inode']
    assert metadata[0]['device'] == metadata[1]['device']
    encoded = gzip.compress(raws[0], compresslevel=1, mtime=0)
    target = guarded(stage / f'{index}.gz')
    with target.open('xb') as stream:
        stream.write(encoded)
        stream.flush()
        os.fsync(stream.fileno())
    with gzip.GzipFile(fileobj=io.BytesIO(read(target))) as stream:
        assert stream.read(32 * 1024**2 + 1) == raws[0]
    rows.append(dict(aliases=metadata, gzip_path=str(target), gzip_bytes=len(encoded), gzip_sha256=sha(encoded)))
plan = dict(rows=rows, closed_run='command-scalar-smoke002',
    restoration='Restore exact bytes/SHA/mode/owner/timestamps at every recorded alias; reestablish original hardlink groups before historical cache consumers. Complete standard gzip bytes remain. Only closed reproducible library caches are removed, never runtime executables or semantic evidence. Protected QA/probe library inputs are excluded.',
    controller_sha256=sha(read(Path(__file__))))
plan_raw = (json.dumps(plan, indent=2) + '\n').encode()
guarded(stage / 'plan.json').write_bytes(plan_raw)
guarded(F / 'evidence/command-cache-alias-preservation058001-plan.json').write_bytes(plan_raw)
for row in rows:
    for alias in row['aliases']:
        path = guarded(P / alias['path'])
        m = path.lstat()
        assert (m.st_dev, m.st_ino) == (alias['device'], alias['inode'])
        assert sha(read(path)) == alias['sha256']
        path.unlink()
        fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
result = dict(groups=len(rows), alias_paths=sum(len(row['aliases']) for row in rows),
    unique_apparent_bytes_reclaimed=sum(row['aliases'][0]['bytes'] - row['gzip_bytes'] for row in rows),
    complete_original_bytes_preserved=True, validation_acceptance=False, plan_sha256=sha(plan_raw))
guarded(F / 'evidence/command-cache-alias-preservation058001-result.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
