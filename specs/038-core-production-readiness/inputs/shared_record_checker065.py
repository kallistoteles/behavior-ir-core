"""Share identical immutable closed checker caches, retaining every raw path."""
import hashlib
import gzip
import io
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
from runner import read, guard_owned_path
from cache_checker_preserve import digest, sync_directory

SUBJECTS = [
    ('evaluation-typing-axiom002', 'evaluation-typing-checks/eval052axiom002'),
    ('evaluation-typing-proof001', 'evaluation-typing-checks/eval052proof001'),
    ('evaluation-typing-axiom001', 'evaluation-typing-checks/eval052axiom001'),
    ('type-resolution-proof001', 'type-resolution-checks/eval053proof001'),
    ('type-resolution-benign001', 'type-resolution-checks/eval053benign001'),
]


def transport(path):
    path = guard_owned_path(path)
    if path.exists():
        return read(path)
    with gzip.GzipFile(fileobj=io.BytesIO(read(guard_owned_path(Path(str(path) + '.gz'))))) as stream:
        raw = stream.read(32 * 1024**2 + 1)
    assert len(raw) <= 32 * 1024**2
    return raw


def main():
    assert not guard_owned_path(P / 'active-tree.json').exists()
    label, subjects = 'eval054001', SUBJECTS
    if len(sys.argv) > 1:
        assert len(sys.argv) == 2 and re.fullmatch('[a-z0-9-]+', sys.argv[1])
        label = sys.argv[1]
        policy = json.loads(read(F / 'inputs' / ('checker-dedup-' + label + '.json')))
        assert set(policy) == {'label', 'subjects'} and policy['label'] == label
        subjects = policy['subjects']
        assert 2 <= len(subjects) <= 10
        for run, relative in subjects:
            assert re.fullmatch('[a-z0-9-]+', run)
            assert re.fullmatch('((evaluation-typing|type-resolution|declaration-validation|entity-construction)-checks|wire-primitive-proofs|registry-construction-checks|model-checks|typing-proofs)/[A-Za-z0-9-]+', relative)
    stage = guard_owned_path(P / ('checker-dedup-' + label))
    stage.mkdir(mode=0o700, exist_ok=False)
    (stage / 'controller.py').write_bytes(read(Path(__file__)))
    rows = []
    for run, relative in subjects:
        receipt_raw = transport(F / 'evidence' / run / 'receipt.json')
        after_raw = transport(F / 'evidence' / (run + '-source-after.json'))
        receipt, after = json.loads(receipt_raw), json.loads(after_raw)
        assert receipt['exit_code'] in (0, 1, -9)
        assert receipt['stop_reason'] in (None, 'CacheGrowthLimit')
        assert receipt['tree_empty'] and receipt['group_empty'] and after['source_unchanged']
        path = guard_owned_path(P / relative / 'compiled/kernel-literal-replay')
        s = path.lstat()
        assert stat.S_ISREG(s.st_mode) and s.st_uid == os.getuid()
        assert s.st_nlink >= 1 if not rows else s.st_nlink == 1
        assert s.st_mode & 0o111 and 0 < s.st_size <= 512 * 1024**2
        with path.open('rb') as stream:
            size, sha = digest(stream)
        rows.append(dict(run=run, path=str(path.relative_to(P)), bytes=size,
                         sha256=sha, mode=stat.S_IMODE(s.st_mode), uid=s.st_uid,
                         gid=s.st_gid, inode=s.st_ino, device=s.st_dev,
                         original_links=s.st_nlink,
                         atime_ns=s.st_atime_ns, mtime_ns=s.st_mtime_ns,
                         original_exit_code=receipt['exit_code'], stop_reason=receipt['stop_reason'],
                         leftovers_killed=receipt['leftovers_killed'],
                         receipt_sha256=hashlib.sha256(receipt_raw).hexdigest(),
                         source_after_sha256=hashlib.sha256(after_raw).hexdigest()))
    anchor = rows[0]
    for row in rows:
        assert tuple(row[k] for k in ['bytes', 'sha256', 'mode', 'uid', 'gid', 'device']) == tuple(
            anchor[k] for k in ['bytes', 'sha256', 'mode', 'uid', 'gid', 'device'])
    plan = dict(format='core038.closed-checker-dedup.v1', rows=rows,
                controller_sha256=hashlib.sha256(read(Path(__file__))).hexdigest(),
                scope='Only the explicitly selected terminal owned checker caches. All original raw paths, bytes, modes and ownership remain. Source, proof exports, receipts and failure statuses are unchanged. CacheGrowthLimit attempts are qualified only for closed storage cleanup, never proof acceptance. Closed aliases are immutable: restore independent copies from the complete anchor and recorded per-path timestamps before any historical consumer requiring mutation or original timestamps.')
    (stage / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
    anchor_path = guard_owned_path(P / anchor['path'])
    for row in rows[1:]:
        path = guard_owned_path(P / row['path'])
        s = path.lstat()
        assert (s.st_ino, s.st_dev, s.st_nlink) == (row['inode'], row['device'], 1)
        with path.open('rb') as stream:
            assert digest(stream) == (row['bytes'], row['sha256'])
        temporary = guard_owned_path(path.parent / ('.checker-dedup-' + label))
        assert not temporary.exists()
        os.link(anchor_path, temporary)
        os.replace(temporary, path)
        sync_directory(path.parent)
    for row in rows:
        path = guard_owned_path(P / row['path'])
        s = path.lstat()
        assert (s.st_ino, s.st_dev, s.st_nlink) == (anchor['inode'], anchor['device'], anchor['original_links'] + len(rows) - 1)
        assert (stat.S_IMODE(s.st_mode), s.st_uid, s.st_gid) == (row['mode'], row['uid'], row['gid'])
        with path.open('rb') as stream:
            assert digest(stream) == (row['bytes'], row['sha256'])
    result = dict(format='core038.closed-checker-dedup-result.v1', files=len(rows),
                  unique_apparent_bytes_reclaimed=sum(row['bytes'] for row in rows[1:]),
                  all_raw_paths_and_bytes_preserved=True, validation_acceptance=False,
                  anchor=anchor['path'], sha256=anchor['sha256'])
    (stage / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    for suffix in ['plan', 'result']:
        guard_owned_path(F / 'evidence' / ('checker-dedup-' + label + '-' + suffix + '.json')).write_bytes(
            read(stage / (suffix + '.json')))
    print(json.dumps(result))


if __name__ == '__main__':
    main()
