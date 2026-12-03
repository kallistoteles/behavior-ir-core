"""Losslessly retain closed new compiler outputs and complete proof exports."""
import gzip
import hashlib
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
from retention_io068 import write_archive, sync_retained

resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2, 512 * 1024**2))
assert not guarded(P / 'active-tree.json').exists()
run, name, expected = sys.argv[1:]
assert run.replace('-', '').isalnum() and name.isalnum() and expected in ['0', '1', 'cache-limit', 'temporary-limit']
load = lambda path: json.loads(read(guarded(path)))
sha = lambda raw: hashlib.sha256(raw).hexdigest()
receiptRaw = read(F / 'evidence' / run / 'receipt.json')
afterRaw = read(F / 'evidence' / (run + '-source-after.json'))
receipt, after = json.loads(receiptRaw), json.loads(afterRaw)
if expected in ['cache-limit', 'temporary-limit']:
    assert receipt['exit_code'] == -9
    assert receipt['stop_reason'] == {'cache-limit': 'CacheGrowthLimit', 'temporary-limit': 'TemporaryGrowthLimit'}[expected]
    assert receipt['tree_empty'] and receipt['group_empty'] and not receipt['leftovers_killed']
    assert after['source_unchanged'] and not after.get('error')
else:
    require_closed(receipt, after, {int(expected)})
original_code = receipt['exit_code']
assert name in receipt['argv'] and 'evaluation_dispatch_gate071.py' in ' '.join(receipt['argv'])
work = guarded(P / 'registry-construction-checks' / name)
subject = load(work / 'subject.json')
for source in subject['sources']:
    raw = read(work / 'project' / (source['module'].replace('.', '/') + '.lean'))
    assert (len(raw), sha(raw)) == (source['bytes'], source['sha256'])
stage = guarded(P / 'dispatch-compiled-retention071' / name)
stage.mkdir(parents=True, mode=0o700, exist_ok=False)
archive = guarded(stage / 'compiled.tar.gz')
rows = []
members = []
modules = [row['module'] for row in subject['sources']] + ['Audit']
for module in modules:
    relative = module.replace('.', '/') + '.olean'
    path = guarded(work / 'compiled' / relative)
    if not path.exists():
        continue
    raw, info = read(path), path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1
    item = tarfile.TarInfo(relative)
    item.size, item.mode, item.uid, item.gid = len(raw), stat.S_IMODE(info.st_mode), info.st_uid, info.st_gid
    item.mtime = info.st_mtime
    members.append((item, raw))
    rows.append(dict(path=str(path), archive_member=relative, bytes=len(raw), sha256=sha(raw),
        mode=item.mode, uid=info.st_uid, gid=info.st_gid, inode=info.st_ino, device=info.st_dev,
        atime_ns=info.st_atime_ns, mtime_ns=info.st_mtime_ns))
write_archive(archive, members)
assert rows
with archive.open('rb') as stream:
    os.fsync(stream.fileno())
with tarfile.open(archive, 'r:gz') as tar:
    assert tar.getnames() == [row['archive_member'] for row in rows]
    for row in rows:
        item = tar.getmember(row['archive_member'])
        assert item.isfile() and item.size == row['bytes']
        with tar.extractfile(item) as stream:
            raw = stream.read(32 * 1024**2 + 1)
        assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
exports = []
if subject['mode'] == 'proof' and original_code == 0:
    output = guarded(P / 'tmp' / (name + '-proof-output'))
    result = load(output / 'result.json')
    assert result['status'] == 'proved_for_declared_subject'
    for relative, expectedSha in [('export-roots/stdout.txt', result['export_sha256']),
        ('wrong-root-proof.jsonl', result['literal_replay_control']['wrong_proof_sha256'])]:
        path = guarded(output / relative)
        raw, info = read(path), path.lstat()
        assert sha(raw) == expectedSha and stat.S_ISREG(info.st_mode) and info.st_nlink == 1
        target = guarded(Path(str(path) + '.gz'))
        encoded = gzip.compress(raw, compresslevel=1, mtime=0)
        with target.open('xb') as stream:
            stream.write(encoded); stream.flush(); os.fsync(stream.fileno())
        with gzip.GzipFile(fileobj=io.BytesIO(read(target))) as stream:
            assert stream.read(32 * 1024**2 + 1) == raw
        exports.append(dict(path=str(path), gzip_path=str(target), bytes=len(raw), sha256=sha(raw),
            gzip_bytes=len(encoded), gzip_sha256=sha(encoded), mode=stat.S_IMODE(info.st_mode),
            uid=info.st_uid, gid=info.st_gid, inode=info.st_ino, device=info.st_dev,
            atime_ns=info.st_atime_ns, mtime_ns=info.st_mtime_ns))
plan = dict(format='core038.evaluation-dispatch-storage071.v1', run=run, work=name,
    original_exit_code=original_code, original_stop_reason=receipt['stop_reason'], receipt_sha256=sha(receiptRaw), source_after_sha256=sha(afterRaw),
    compiled=rows, compiled_archive=str(archive), compiled_archive_bytes=archive.stat().st_size,
    compiled_archive_sha256=sha(read(archive)), complete_exports=exports,
    restoration='Restore complete .olean tar members and export gzip files to the exact indexed raw paths in staging before historical raw-only consumers; verify bytes/SHA/mode/owner and recorded timestamps. Complete source projects, commands, audits, proof terms and original failure statuses remain. No proof acceptance follows from storage preservation.',
    validation_acceptance=False)
with guarded(stage / 'plan.json').open('x') as stream:
    json.dump(plan, stream, indent=2); stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
sync_retained([archive, stage / 'plan.json', *[row['gzip_path'] for row in exports]],
    [stage, stage.parent, *[Path(row['gzip_path']).parent for row in exports],
     *[Path(row['gzip_path']).parent.parent for row in exports]])
for row in rows + exports:
    path = guarded(row['path'])
    assert path.lstat().st_ino == row['inode'] and sha(read(path)) == row['sha256']
    path.unlink()
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
guarded(F / 'evidence' / (name + '-storage071.json')).write_text(json.dumps(plan, indent=2) + '\n')
print(json.dumps(dict(compiled_files=len(rows), cache_reclaimed_bytes=sum(row['bytes'] for row in rows),
    temporary_export_bytes_reclaimed=sum(row['bytes'] - row['gzip_bytes'] for row in exports),
    complete_original_bytes_preserved=True)))
