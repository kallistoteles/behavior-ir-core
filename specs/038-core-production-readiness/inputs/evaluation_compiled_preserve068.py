"""Preserve complete closed development compiler outputs before reclaiming them."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import resource
import stat
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed
from retention_io068 import sync_retained

resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2, 512 * 1024**2))
assert not guarded(P / 'active-tree.json').exists()
sha = lambda raw: hashlib.sha256(raw).hexdigest()
subjects = [('query-evaluation-development004', 'query-evaluation-development/query063004/QueryEvaluation.olean'),
    ('query-evaluation-development007', 'query-evaluation-development/query063007/QueryEvaluation.olean')]
subjects += [(f'evaluation-operator-development{i:03d}',
    f'evaluation-operator-development/operator068dev{i:03d}/compiled/Core038/EvaluationOperators.olean')
    for i in [6, 11, 13, 16]]
stage = guarded(P / 'evaluation-compiled-preservation068001')
stage.mkdir(mode=0o700, exist_ok=False)
rows = []
for index, (run, relative) in enumerate(subjects):
    receipt = read(F / 'evidence' / run / 'receipt.json')
    after = read(F / 'evidence' / (run + '-source-after.json'))
    require_closed(json.loads(receipt), json.loads(after), {0})
    path = guarded(P / relative)
    raw, info = read(path), path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1
    target = guarded(stage / f'{index}.olean.gz')
    encoded = gzip.compress(raw, compresslevel=1, mtime=0)
    with target.open('xb') as stream:
        stream.write(encoded); stream.flush(); os.fsync(stream.fileno())
    with gzip.GzipFile(fileobj=io.BytesIO(read(target))) as stream:
        assert stream.read(32 * 1024**2 + 1) == raw
    rows.append(dict(path=str(path), gzip_path=str(target), bytes=len(raw), sha256=sha(raw),
        gzip_bytes=len(encoded), gzip_sha256=sha(encoded), mode=stat.S_IMODE(info.st_mode),
        uid=info.st_uid, gid=info.st_gid, inode=info.st_ino, device=info.st_dev,
        atime_ns=info.st_atime_ns, mtime_ns=info.st_mtime_ns,
        run=run, receipt_sha256=sha(receipt), source_after_sha256=sha(after)))
plan = dict(format='core038.evaluation-compiled-preservation068.v1', rows=rows,
    restoration='Restore the exact raw path from its complete standard gzip and verify bytes/SHA/mode/ownership/timestamps before a historical consumer needing the compiled file. Development compilation grants no fresh-kernel or native proof acceptance.',
    validation_acceptance=False, sources_and_proof_exports_unchanged=True)
with guarded(stage / 'plan.json').open('x') as stream:
    json.dump(plan, stream, indent=2); stream.write('\n'); stream.flush(); os.fsync(stream.fileno())
sync_retained([stage / 'plan.json', *[row['gzip_path'] for row in rows]], [stage, stage.parent])
for row in rows:
    path = guarded(row['path'])
    assert path.lstat().st_ino == row['inode'] and sha(read(path)) == row['sha256']
    path.unlink()
    fd = os.open(path.parent, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
guarded(F / 'evidence/evaluation-compiled-preservation068001.json').write_text(json.dumps(plan, indent=2) + '\n')
print(json.dumps(dict(files=len(rows), bytes_reclaimed=sum(row['bytes']-row['gzip_bytes'] for row in rows))))
