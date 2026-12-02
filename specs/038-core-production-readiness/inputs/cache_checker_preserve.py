"""Losslessly retain closed, reproducible checker executables before reclamation."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guard_owned_path

LIMIT = 512 * 1024**2


def digest(stream):
    total, h = 0, hashlib.sha256()
    while block := stream.read(65536):
        total += len(block)
        if total > LIMIT:
            raise ValueError('ExecutableBound')
        h.update(block)
    return total, h.hexdigest()


def sync_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def main():
    assert not guard_owned_path(P / 'active-tree.json').exists()
    stage = guard_owned_path(P / 'checker-preservation-eval052001')
    stage.mkdir(mode=0o700, exist_ok=False)
    (stage / 'controller.py').write_bytes(read(Path(__file__)))
    subjects = [('evaluation-typing-proof002', 'eval052proof002'),
                ('evaluation-typing-benign001', 'eval052benign001'),
                ('evaluation-typing-wrong-root001', 'eval052wrongroot001')]
    rows = []
    for run, case in subjects:
        receipt = json.loads(read(F / 'evidence' / run / 'receipt.json'))
        after = json.loads(read(F / 'evidence' / (run + '-source-after.json')))
        assert receipt['exit_code'] in (0, 1) and receipt['stop_reason'] is None
        assert receipt['tree_empty'] and receipt['group_empty']
        assert not receipt['leftovers_killed'] and after['source_unchanged']
        path = guard_owned_path(P / 'evaluation-typing-checks' / case /
                                'compiled/kernel-literal-replay')
        s = path.lstat()
        assert stat.S_ISREG(s.st_mode) and s.st_uid == os.getuid()
        assert s.st_nlink == 1 and s.st_mode & 0o111 and 0 < s.st_size <= LIMIT
        with path.open('rb') as stream:
            size, sha = digest(stream)
        assert size == s.st_size
        rows.append(dict(run=run, path=str(path.relative_to(P)), bytes=size,
                         sha256=sha, mode=stat.S_IMODE(s.st_mode), uid=s.st_uid,
                         gid=s.st_gid, inode=s.st_ino, device=s.st_dev,
                         mtime_ns=s.st_mtime_ns, atime_ns=s.st_atime_ns,
                         gzip_path=case + '.gz'))
    plan = dict(format='core038.closed-checker-preservation.v1', rows=rows,
                controller_sha256=hashlib.sha256(read(Path(__file__))).hexdigest(),
                scope='Closed owned reproducible checker executables only. All source, proof exports, logs and receipts remain. Standard gzip is fully roundtrip-verified and synced before unlink. Restore exact bytes and recorded metadata before any consumer requiring the old path. No validation result is promoted.')
    (stage / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
    saved = []
    for row in rows:
        path = guard_owned_path(P / row['path'])
        target = guard_owned_path(stage / row['gzip_path'])
        with path.open('rb') as source, target.open('xb') as output:
            with gzip.GzipFile(filename='', fileobj=output, mode='wb',
                               compresslevel=1, mtime=0) as encoded:
                while block := source.read(65536):
                    encoded.write(block)
            output.flush()
            os.fsync(output.fileno())
        os.chmod(target, 0o600)
        sync_directory(stage)
        with gzip.open(target, 'rb') as decoded:
            assert digest(decoded) == (row['bytes'], row['sha256'])
        s = path.lstat()
        assert (s.st_ino, s.st_dev, s.st_nlink) == (row['inode'], row['device'], 1)
        with path.open('rb') as source:
            assert digest(source) == (row['bytes'], row['sha256'])
        with target.open('rb') as encoded:
            size, sha = digest(encoded)
        path.unlink()
        sync_directory(path.parent)
        saved.append(dict(path=row['path'], gzip_bytes=size, gzip_sha256=sha))
    result = dict(format='core038.closed-checker-preservation-result.v1',
                  files=len(rows), all_original_bytes_preserved=True,
                  bytes_reclaimed=sum(x['bytes'] for x in rows) -
                                  sum(x['gzip_bytes'] for x in saved),
                  validation_acceptance=False, rows=saved)
    (stage / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    for name in ['plan', 'result']:
        guard_owned_path(F / 'evidence' / ('checker-preservation-eval052001-' +
                                          name + '.json')).write_bytes(read(stage / (name + '.json')))
    print(json.dumps({k: v for k, v in result.items() if k != 'rows'}))


if __name__ == '__main__':
    main()
