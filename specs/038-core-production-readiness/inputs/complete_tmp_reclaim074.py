"""Reclaim two closed raw cohorts only after checking their complete existing archive."""
import hashlib
import gzip
import io
import json
import os
from pathlib import Path
import resource
import stat
import sys
import tarfile

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed
from source_manifest import verify

assert not guarded(P / 'active-tree.json').exists()
resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
resource.setrlimit(resource.RLIMIT_AS, (512*1024**2, 512*1024**2))
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
quality = json.loads(read(F / 'evidence/current-native-quality-019.json'))
verify(R, F / 'evidence', quality['files_manifest'])
archive_root = guarded(P / 'endpoint-retention001')
manifest_raw = read(archive_root / 'manifest.json')
manifest = json.loads(manifest_raw)
sha = lambda raw: hashlib.sha256(raw).hexdigest()
archive = guarded(archive_root / 'inputs.tar.xz')
assert (len(read(archive)), sha(read(archive))) == (manifest['archive_bytes'], manifest['archive_sha256'])
roots = ['tmp/endpoint-endpoint002-n256-h8', 'tmp/endpoint-endpoint002-n256-h128']
closures = []
for case in ['n256-h8', 'n256-h128']:
    for run in ['endpoint-cell-' + case + '-001', 'endpoint-restart-' + case + '-001']:
        receipt_path = guarded(F / 'evidence' / run / 'receipt.json')
        if receipt_path.exists():
            receipt = read(receipt_path)
        else:
            with gzip.GzipFile(fileobj=io.BytesIO(read(Path(str(receipt_path) + '.gz')))) as stream:
                receipt = stream.read(32*1024**2 + 1)
            assert len(receipt) <= 32*1024**2
        after = read(F / 'evidence' / (run + '-source-after.json'))
        require_closed(json.loads(receipt), json.loads(after), {0})
        closures.append(dict(run=run, receipt_sha256=sha(receipt), after_sha256=sha(after)))
rows = [dict(row) for row in manifest['entries'] if any(row['private_path'].startswith(root + '/') for root in roots)]
assert len(rows) == 964
indexed = {row['private_path'] for row in rows}
actual = set()
directories = []
for root in roots:
    for current, dirs, names in os.walk(guarded(P / root)):
        assert not any(n in ['parameters.bin', 'compression_prover_key.bin'] for n in dirs + names)
        directory = guarded(Path(current)); directories.append(str(directory.relative_to(P)))
        for name in names:
            path = guarded(directory / name)
            actual.add(str(path.relative_to(P)))
assert actual == indexed
members = {}
for row in rows:
    path = guarded(P / row['private_path']); info = path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.getuid()
    raw = read(path)
    assert (len(raw), sha(raw), stat.S_IMODE(info.st_mode)) == (row['bytes'], row['sha256'], row['mode'])
    row.update(inode=info.st_ino, device=info.st_dev, uid=info.st_uid, gid=info.st_gid)
    members.setdefault(row['archive_member'], []).append(row)
verified = set()
with tarfile.open(archive, 'r|xz') as tar:
    for member in tar:
        if member.name not in members:
            continue
        assert member.isfile() and member.name not in verified and member.size <= 32*1024**2
        raw = tar.extractfile(member).read(32*1024**2 + 1)
        for row in members[member.name]:
            assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
            assert read(P / row['private_path']) == raw
        verified.add(member.name)
assert verified == set(members)
work = guarded(P / 'complete-tmp-preservation074001')
work.mkdir(mode=0o700, exist_ok=False)
plan = dict(format='core038.complete-tmp-preservation.v1', roots=roots, rows=rows,
            directories=directories, closures=closures, archive_path=str(archive),
            archive_bytes=manifest['archive_bytes'], archive_sha256=manifest['archive_sha256'],
            original_manifest_sha256=sha(manifest_raw), native_source_manifest=quality['files_manifest'],
            restore_before_historical_raw_only_consumers=True,
            restore='Recreate listed owned directories; stream each named full member from the standard tar/xz to every mapped private_path, restoring bytes/SHA/mode before old raw-only consumers.')
for path, raw in [(work / 'controller.py', read(Path(__file__))),
                  (work / 'plan.json', (json.dumps(plan, indent=2)+'\n').encode())]:
    with guarded(path).open('xb') as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
fd = os.open(work, os.O_RDONLY | os.O_DIRECTORY)
try: os.fsync(fd)
finally: os.close(fd)
for row in rows:
    path = guarded(P / row['private_path']); info = path.lstat(); raw = read(path)
    assert (info.st_ino, info.st_dev, info.st_nlink, len(raw), sha(raw)) == (row['inode'], row['device'], 1, row['bytes'], row['sha256'])
    path.unlink()
for relative in sorted(directories, key=lambda p: len(Path(p).parts), reverse=True):
    guarded(P / relative).rmdir()
verify(R, F / 'evidence', quality['files_manifest'])
result = dict(format='core038.complete-tmp-preservation-result.v1', files=len(rows),
              temporary_bytes_reclaimed=sum(row['bytes'] for row in rows),
              all_original_bytes_preserved=True, archive_sha256=manifest['archive_sha256'],
              private_plan=str(work / 'plan.json'), protected_artifact_access=False)
guarded(F / 'evidence/complete-tmp-preservation-074.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps(result))
