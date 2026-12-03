"""Remove one closed raw export only after its complete archived member matches."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tarfile

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded

sha = lambda raw: hashlib.sha256(raw).hexdigest()


def transport(path):
    path = guarded(path)
    if path.exists():
        return read(path)
    with gzip.GzipFile(fileobj=io.BytesIO(read(guarded(Path(str(path) + '.gz'))))) as stream:
        raw = stream.read(32 * 1024**2 + 1)
    assert len(raw) <= 32 * 1024**2
    return raw


assert not guarded(P / 'active-tree.json').exists()
run = 'expression-model-proof002'
receipt_raw = transport(F / 'evidence' / run / 'receipt.json')
after_raw = transport(F / 'evidence' / (run + '-source-after.json'))
receipt, after = json.loads(receipt_raw), json.loads(after_raw)
assert receipt['exit_code'] == -9 and receipt['stop_reason'] == 'CacheGrowthLimit'
assert receipt['tree_empty'] and receipt['group_empty'] and not receipt['leftovers_killed']
assert after['source_unchanged']
package = F / 'evidence/expression-model-pilot-001'
reference = json.loads(read(package / 'archive-reference.json'))
manifest_path = package / 'manifest.json.gz'
manifest_raw = read(manifest_path)
assert manifest_raw == subprocess.check_output(['git', 'show', reference['published_commit'] + ':' + str(manifest_path.relative_to(R))], cwd=R)
with gzip.GzipFile(fileobj=io.BytesIO(manifest_raw)) as stream:
    decoded = stream.read(32 * 1024**2 + 1)
assert len(decoded) <= 32 * 1024**2
manifest = json.loads(decoded)
relative = 'expression-model-checks/proof2/check/export-roots/stdout.txt'
rows = [row for row in manifest['entries'] if row.get('relative_path') == relative]
assert len(rows) == 1
row = rows[0]
path = guarded(P / relative)
raw = read(path)
metadata = path.lstat()
assert stat.S_ISREG(metadata.st_mode) and metadata.st_uid == os.getuid() and metadata.st_nlink == 1
assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
archive = guarded(Path(reference['private_mirror']))
archive_raw = read(archive)
assert (len(archive_raw), sha(archive_raw)) == (reference['bytes'], reference['sha256'])
assert archive_raw == subprocess.check_output(reference['restore_argv'], cwd=R)
with tarfile.open(fileobj=io.BytesIO(archive_raw), mode='r:xz') as tar:
    member = tar.getmember(row['archive_member'])
    assert member.isfile() and member.size == len(raw)
    with tar.extractfile(member) as stream:
        assert stream.read(32 * 1024**2 + 1) == raw
stage = guarded(P / 'acceptance-archive-capacity064001')
stage.mkdir(mode=0o700, exist_ok=False)
guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
plan = dict(format='core038.closed-export-archive-reference.v1', path=str(path),
            bytes=len(raw), sha256=sha(raw), mode=stat.S_IMODE(metadata.st_mode),
            uid=metadata.st_uid, gid=metadata.st_gid, inode=metadata.st_ino, device=metadata.st_dev,
            atime_ns=metadata.st_atime_ns, mtime_ns=metadata.st_mtime_ns,
            archive_reference=str(package / 'archive-reference.json'), archive_member=row['archive_member'],
            published_commit=reference['published_commit'], manifest_sha256=sha(manifest_raw),
            closure_receipt_sha256=sha(receipt_raw), closure_source_after_sha256=sha(after_raw),
            original_exit_code=-9, original_stop_reason='CacheGrowthLimit', validation_acceptance=False,
            controller_sha256=sha(read(Path(__file__))),
            restoration='Restore the complete recorded tar member from the exact published Git archive or verified complete private mirror to this exact raw path; verify bytes/SHA and restore mode/ownership/timestamps before historical raw-only consumers. The original failed proof remains failed.')
encoded = (json.dumps(plan, indent=2) + '\n').encode()
for destination in [stage / 'plan.json', F / 'evidence/acceptance-archive-capacity064001-plan.json']:
    with guarded(destination).open('xb') as stream:
        stream.write(encoded)
        stream.flush()
        os.fsync(stream.fileno())
assert sha(read(path)) == row['sha256'] and path.lstat().st_ino == metadata.st_ino
path.unlink()
fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
try:
    os.fsync(fd)
finally:
    os.close(fd)
print(json.dumps(dict(bytes_reclaimed=len(raw), complete_archived_member_verified=True, validation_acceptance=False)))
