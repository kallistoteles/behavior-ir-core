"""Reclaim only exact closed067 raw files with two complete retained copies."""
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read
from phase_profile_logic import require_closed
from prepared_replay_retain067 import guarded, validate, walk, sha
from retention_io068 import sync_retained

def load(path):
    return json.loads(read(guarded(path)))

for run in ['prepared-replay-candidate-run001', 'prepared-replay-candidate-restart001',
            'prepared-replay-endpoint-compare001', 'evaluation-operator-development006']:
    require_closed(load(F / 'evidence' / run / 'receipt.json'),
                   load(F / 'evidence' / (run + '-source-after.json')), {0})
public = F / 'evidence/prepared-replay-pilot-067'
private = P / 'prepared-replay-retention067001'
manifest = load(public / 'manifest.json')
git = '/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git'
published = subprocess.check_output([git, 'show',
    '216ee6461aa10639e45cb07bb6547855fe33b1f4:specs/038-core-production-readiness/evidence/prepared-replay-pilot-067/manifest.json'], cwd=R)
assert published == read(public / 'manifest.json') == read(private / 'manifest.json')
for archive in [public, private]:
    validate(archive, manifest)
    for name in ['manifest.json', 'inputs.tar.xz']:
        with guarded(archive / name).open('rb') as stream:
            os.fsync(stream.fileno())
    fd = os.open(guarded(archive), os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
root = guarded(P / 'tmp/prepared-replay067-candidate-n256-h8')
rows = [row for row in manifest['entries'] if Path(row['path']).is_relative_to(root)]
actual = list(walk(root))
assert len(rows) == 422 and {str(path) for path in actual} == {row['path'] for row in rows}
for row in rows:
    path = guarded(row['path'])
    raw, info = read(path), path.stat()
    assert (len(raw), sha(raw), stat.S_IMODE(info.st_mode), info.st_uid, info.st_gid, info.st_mtime_ns) == (
        row['bytes'], row['sha256'], row['mode'], row['uid'], row['gid'], row['mtime_ns'])
directories = [row for row in manifest['directories'] if Path(row['path']).is_relative_to(root)]
stage = guarded(P / 'evaluation-capacity068001')
stage.mkdir(mode=0o700, exist_ok=False)
plan = dict(format='core038.evaluation-capacity068.v1', files=rows, directories=directories,
    published_commit='216ee6461aa10639e45cb07bb6547855fe33b1f4',
    archive_paths=[str(public), str(private)], manifest_sha256=sha(published),
    archive_sha256=manifest['archive_sha256'], restore=manifest['restoration'],
    reclaimed_bytes=sum(row['bytes'] for row in rows))
with guarded(stage / 'plan.json').open('x') as stream:
    json.dump(plan, stream, indent=2); stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
sync_retained([stage / 'plan.json'], [stage, stage.parent])
for row in rows:
    guarded(row['path']).unlink()
for row in sorted(directories, key=lambda row: len(Path(row['path']).parts), reverse=True):
    guarded(row['path']).rmdir()
result = dict(plan_sha256=sha(read(stage / 'plan.json')), reclaimed_bytes=plan['reclaimed_bytes'],
    files=len(rows), retained_complete_copies=2, protected_artifacts_accessed=False)
guarded(stage / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
guarded(F / 'evidence/evaluation-capacity068001.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
