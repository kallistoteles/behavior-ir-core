"""Temporarily reclaim one fully archived closed baseline executable; restore exactly."""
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
from runner import read
from phase_profile_logic import require_closed
from prepared_replay_retain067 import guarded, validate, sha
from retention_io068 import sync_retained

resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2, 512 * 1024**2))
assert not guarded(P / 'active-tree.json').exists()
mode = sys.argv[1]
assert mode in ['park', 'restore'] and len(sys.argv) == 2
for run in ['prepared-replay-baseline-run001', 'prepared-replay-baseline-restart001',
            'evaluation-operator-development019']:
    require_closed(json.loads(read(F / 'evidence' / run / 'receipt.json')),
        json.loads(read(F / 'evidence' / (run + '-source-after.json'))), {0})
private, public = P / 'prepared-replay-retention067001', F / 'evidence/prepared-replay-pilot-067'
manifestRaw = read(private / 'manifest.json')
assert manifestRaw == read(public / 'manifest.json')
manifest = json.loads(manifestRaw)
for retained in [private, public]:
    validate(retained, manifest)
    for filename in ['manifest.json', 'inputs.tar.xz']:
        with guarded(retained / filename).open('rb') as stream:
            os.fsync(stream.fileno())
path = guarded(P / 'endpoint-projects/endpoint065owner/endpoint.exe')
rows = [row for row in manifest['entries'] if row['path'] == str(path)]
assert len(rows) == 1
row = rows[0]
assert (row['bytes'], row['sha256']) == (11105264,
    '2bd4951150b82a5c0e667fe440569cf7cc06ba0298d441a10fe6786d81b6f716')
stage = guarded(P / 'evaluation-baseline-capacity068001')
if mode == 'park':
    stage.mkdir(mode=0o700, exist_ok=False)
    raw, info = read(path), path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1
    assert (len(raw), sha(raw), stat.S_IMODE(info.st_mode), info.st_uid, info.st_gid) == (
        row['bytes'], row['sha256'], row['mode'], row['uid'], row['gid'])
    plan = dict(file=row, manifest_sha256=sha(manifestRaw), archive_sha256=manifest['archive_sha256'],
        complete_copies=[str(private), str(public)], inode=info.st_ino,
        restore_before_final_publication=True, validation_acceptance=False)
    with guarded(stage / 'plan.json').open('x') as stream:
        json.dump(plan, stream, indent=2); stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
    sync_retained([stage / 'plan.json', private / 'inputs.tar.xz', public / 'inputs.tar.xz'],
        [stage, stage.parent, private, public])
    path.unlink()
else:
    plan = json.loads(read(stage / 'plan.json'))
    assert plan['file'] == row and plan['manifest_sha256'] == sha(manifestRaw) and not path.exists()
    with tarfile.open(guarded(private / 'inputs.tar.xz'), 'r:xz') as tar:
        member = tar.getmember(row['archive_member'])
        assert member.isfile() and member.size == row['bytes']
        with tar.extractfile(member) as stream:
            raw = stream.read(32 * 1024**2 + 1)
    assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
    with path.open('xb') as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    assert read(path) == raw
    os.chmod(path, row['mode'])
    os.utime(path, ns=(row['atime_ns'], row['mtime_ns']))
    sync_retained([path], [path.parent])
    info = path.stat()
    assert (stat.S_IMODE(info.st_mode), info.st_uid, info.st_gid, info.st_atime_ns, info.st_mtime_ns) == (
        row['mode'], row['uid'], row['gid'], row['atime_ns'], row['mtime_ns'])
fd = os.open(path.parent, os.O_DIRECTORY)
try:
    os.fsync(fd)
finally:
    os.close(fd)
result = dict(mode=mode, bytes=row['bytes'], file_sha256=row['sha256'],
    complete_retained_copies=2, validation_acceptance=False)
guarded(stage / (mode + '.json')).write_text(json.dumps(result, indent=2) + '\n')
guarded(F / 'evidence' / ('evaluation-baseline-capacity068-' + mode + '.json')).write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
