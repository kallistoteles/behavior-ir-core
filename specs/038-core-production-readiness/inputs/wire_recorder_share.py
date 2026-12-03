"""Share only identical, immutable recorder sources from terminal 055 jobs."""
import json
import os
from pathlib import Path
import re
import stat
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from wire_primitive_result import RUNS, closure, sha
from retention_io068 import sync_retained

assert not guarded(P / 'active-tree.json').exists()
label, subjects = 'wire-recorder-share-001', list(RUNS.items())
if len(sys.argv) > 1:
    label = sys.argv[1]
    assert len(sys.argv) == 2 and re.fullmatch('[a-z0-9-]+', label)
    policy = json.loads(read(F / 'inputs' / ('recorder-share-' + label + '.json')))
    assert set(policy) == {'label', 'subjects'} and policy['label'] == label
    subjects = policy['subjects']
    assert 2 <= len(subjects) <= 128 and len({run for run, _ in subjects}) == len(subjects)
    assert all(re.fullmatch('[a-z0-9-]+', run) and type(code) is int and code in [0, 1] for run, code in subjects)
rows = []
for run, code in subjects:
    closure(run, code)
    path = guarded(F / 'evidence' / run / 'source-context/recorder.py')
    raw = read(path)
    metadata = path.lstat()
    assert stat.S_ISREG(metadata.st_mode) and metadata.st_uid == os.getuid()
    receipt = json.loads(read(F / 'evidence' / run / 'receipt.json'))
    assert (len(raw), sha(raw)) == (receipt['monitor_source_ref']['bytes'], receipt['monitor_source_ref']['sha256'])
    rows.append(dict(path=str(path), bytes=len(raw), sha256=sha(raw), mode=stat.S_IMODE(metadata.st_mode),
                     uid=metadata.st_uid, gid=metadata.st_gid, inode=metadata.st_ino, device=metadata.st_dev,
                     links=metadata.st_nlink, mtime_ns=metadata.st_mtime_ns, atime_ns=metadata.st_atime_ns))
anchor = Path(rows[0]['path'])
for row in rows:
    assert tuple(row[key] for key in ['bytes', 'sha256', 'mode', 'uid', 'gid', 'device']) == tuple(rows[0][key] for key in ['bytes', 'sha256', 'mode', 'uid', 'gid', 'device'])
assert all(row['links'] == 1 for row in rows[1:])
plan = guarded(F / 'evidence' / (label + '-plan.json'))
assert not plan.exists()
plan.write_text(json.dumps(dict(rows=rows, scope='Closed immutable identical recorder bytes only. All raw paths, bytes, modes and ownership remain. Restore independent copies and recorded per-path times before a historical consumer needing mutation or original timestamps.'), indent=2) + '\n')
sync_retained([plan, anchor], [plan.parent, anchor.parent])
for row in rows[1:]:
    path = guarded(Path(row['path']))
    assert read(path) == read(anchor) and path.lstat().st_nlink == 1
    temporary = guarded(path.with_name(label + '.tmp'))
    assert not temporary.exists()
    os.link(anchor, temporary)
    os.replace(temporary, path)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
for row in rows:
    path = Path(row['path'])
    assert sha(read(path)) == row['sha256'] and path.lstat().st_ino == anchor.lstat().st_ino
result = dict(files=len(rows), unique_apparent_bytes_reclaimed=sum(row['bytes'] for row in rows[1:]),
              all_raw_paths_and_bytes_preserved=True, validation_acceptance=False)
guarded(F / 'evidence' / (label + '-result.json')).write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
