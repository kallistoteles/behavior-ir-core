"""Losslessly retain closed proof exports, including their original outcomes."""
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


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(read(guarded(path)))


def transport(path):
    path = guarded(path)
    if path.exists():
        return read(path)
    with gzip.GzipFile(fileobj=io.BytesIO(read(guarded(Path(str(path) + '.gz'))))) as stream:
        raw = stream.read(32 * 1024**2 + 1)
    assert len(raw) <= 32 * 1024**2
    return raw


assert not guarded(P / 'active-tree.json').exists()
subjects = [('native-primitive-proof001', 'native-primitive-proofs/proof1', False), ('native-primitive-benign-proof001', 'native-primitive-proofs/benign1', False)]
rows = []
for run, relative, failed in subjects:
    receipt_raw = transport(F / 'evidence' / run / 'receipt.json')
    after_raw = transport(F / 'evidence' / (run + '-source-after.json'))
    receipt, after = json.loads(receipt_raw), json.loads(after_raw)
    if failed:
        assert receipt['exit_code'] == -9 and receipt['stop_reason'] == 'CacheGrowthLimit' and not receipt['leftovers_killed']
        assert receipt['tree_empty'] and receipt['group_empty'] and after['source_unchanged']
    else:
        require_closed(receipt, after, {0})
    work = guarded(P / relative)
    result = load(work / 'check/result.json')
    # These closed subjects are completely retained in published049/057; restore raw paths before historical consumers.
    files = ['export-roots/stdout.txt'] if run == 'registry-construction-benign001' else [
        'export-roots/stdout.txt', 'wrong-root-proof.jsonl']
    for filename in files:
        path = guarded(work / 'check' / filename)
        metadata = path.lstat()
        assert stat.S_ISREG(metadata.st_mode) and metadata.st_uid == os.getuid() and metadata.st_nlink == 1
        raw = read(path)
        expected = result['export_sha256'] if filename.startswith('export-roots/') else result['literal_replay_control']['wrong_proof_sha256']
        assert sha(raw) == expected
        target = guarded(Path(str(path) + '.gz'))
        encoded = gzip.compress(raw, compresslevel=1, mtime=0)
        if target.exists():
            with gzip.GzipFile(fileobj=io.BytesIO(read(target))) as stream:
                assert stream.read(32 * 1024**2 + 1) == raw
            encoded = read(target)
        else:
            with target.open('xb') as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
        with gzip.GzipFile(fileobj=io.BytesIO(read(target))) as stream:
            assert stream.read(32 * 1024**2 + 1) == raw
        rows.append(dict(path=str(path), gzip_path=str(target), bytes=len(raw), sha256=sha(raw),
            gzip_bytes=len(encoded), gzip_sha256=sha(encoded), mode=stat.S_IMODE(metadata.st_mode),
            uid=metadata.st_uid, gid=metadata.st_gid, inode=metadata.st_ino, device=metadata.st_dev,
            atime_ns=metadata.st_atime_ns, mtime_ns=metadata.st_mtime_ns,
            run=run, exit_code=receipt['exit_code'], stop_reason=receipt['stop_reason'],
            receipt_sha256=sha(receipt_raw), source_after_sha256=sha(after_raw), validation_acceptance=False))
plan = dict(format='core038.complete-proof-export-preservation.v1', rows=rows,
    controller_sha256=sha(read(Path(__file__))),
    restoration='Before a historical raw-only consumer, restore each exact raw path from its complete standard gzip and verify byte count/SHA, owner/mode and recorded timestamps. Complete proof terms are retained. The original run status is unchanged; preservation grants no proof acceptance.')
plan_path = guarded(F / 'evidence/acceptance-capacity064001-plan.json')
assert not plan_path.exists()
plan_path.write_text(json.dumps(plan, indent=2) + '\n')
fd = os.open(plan_path, os.O_RDONLY)
try:
    os.fsync(fd)
finally:
    os.close(fd)
for row in rows:
    path, target = guarded(Path(row['path'])), guarded(Path(row['gzip_path']))
    assert path.lstat().st_ino == row['inode'] and sha(read(path)) == row['sha256']
    with gzip.GzipFile(fileobj=io.BytesIO(read(target))) as stream:
        restored = stream.read(32 * 1024**2 + 1)
    assert (len(restored), sha(restored)) == (row['bytes'], row['sha256'])
    path.unlink()
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
print(json.dumps(dict(files=len(rows), bytes_reclaimed=sum(row['bytes'] - row['gzip_bytes'] for row in rows),
                      complete_original_proof_bytes_preserved=True, validation_acceptance=False)))
