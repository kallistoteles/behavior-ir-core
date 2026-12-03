"""Preserve complete failed-attempt proof exports in standard gzip form."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import resource
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from retention_io068 import sync_retained
resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2, 512 * 1024**2))

assert not guarded(P / 'active-tree.json').exists()
run = 'normalization-benign069001'
receipt = json.loads(read(F / 'evidence' / run / 'receipt.json'))
after = json.loads(read(F / 'evidence' / (run + '-source-after.json')))
assert receipt['tree_empty'] and receipt['group_empty'] and after['source_unchanged']
assert receipt['exit_code'] == -9 and receipt['stop_reason'] == 'TemporaryGrowthLimit'
rows = []
sha = lambda raw: hashlib.sha256(raw).hexdigest()
base = P / 'tmp/normalization069benign001-proof-output'
stage = guarded(P / 'normalization-failed-exports069001')
stage.mkdir(mode=0o700, exist_ok=False)
guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
for relative in ['export-roots/stdout.txt', 'wrong-root-proof.jsonl']:
    path = guarded(base / relative)
    metadata = path.lstat()
    assert stat.S_ISREG(metadata.st_mode) and metadata.st_uid == os.getuid() and metadata.st_nlink == 1
    raw = read(path)
    target = guarded(stage / ('original.gz' if relative.startswith('export-roots') else 'invalid.gz'))
    assert not target.exists()
    encoded = gzip.compress(raw, compresslevel=1, mtime=0)
    with target.open('xb') as stream:
        stream.write(encoded)
        stream.flush()
        os.fsync(stream.fileno())
    with gzip.GzipFile(fileobj=io.BytesIO(read(target))) as stream:
        assert stream.read(32 * 1024**2 + 1) == raw
    rows.append(dict(path=str(path), gzip_path=str(target), bytes=len(raw), sha256=sha(raw),
        gzip_bytes=len(encoded), gzip_sha256=sha(encoded), mode=stat.S_IMODE(metadata.st_mode),
        uid=metadata.st_uid, gid=metadata.st_gid, inode=metadata.st_ino, device=metadata.st_dev,
        atime_ns=metadata.st_atime_ns, mtime_ns=metadata.st_mtime_ns))
plan = dict(rows=rows, original_run=run, exit_code=-9, stop_reason='TemporaryGrowthLimit', acceptance=False,
    restoration='Restore exact raw paths from complete standard gzip with recorded bytes/SHA/mode/owner/timestamps before historical raw-only consumers. Complete proof terms are retained; failed status is unchanged.',
    controller_sha256=sha(read(Path(__file__))))
plan_path = guarded(F / 'evidence/normalization-failed-export-preservation069001.json')
plan_path.write_text(json.dumps(plan, indent=2) + '\n')
guarded(stage / 'plan.json').write_bytes(read(plan_path))
sync_retained([stage / 'controller.py', stage / 'plan.json', plan_path, *[row['gzip_path'] for row in rows]], [stage, stage.parent, plan_path.parent])
for row in rows:
    path = guarded(Path(row['path']))
    assert path.lstat().st_ino == row['inode'] and sha(read(path)) == row['sha256']
    path.unlink()
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
print(json.dumps(dict(files=len(rows), bytes_reclaimed=sum(row['bytes'] - row['gzip_bytes'] for row in rows),
                      complete_original_proof_bytes_preserved=True, acceptance=False)))
