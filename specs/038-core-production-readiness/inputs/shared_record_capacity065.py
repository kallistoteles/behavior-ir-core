"""Share byte-identical compiler artifacts from seven explicitly closed probes."""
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
anchors, rows, closures = {}, [], []
for index in range(1, 8):
    run, case = f'typing-dispatch-development{index:03}', f'dispatch{index:03}'
    receipt_raw = transport(F / 'evidence' / run / 'receipt.json')
    after_raw = transport(F / 'evidence' / (run + '-source-after.json'))
    receipt = json.loads(receipt_raw)
    require_closed(receipt, json.loads(after_raw), {0, 1})
    assert receipt['argv'][-1] == case
    closures.append(dict(run=run, exit_code=receipt['exit_code'], receipt_sha256=sha(receipt_raw), source_after_sha256=sha(after_raw)))
    root = guarded(P / 'typing-dispatch-probes' / case / 'compiled')
    for directory, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = sorted(n for n in dirs if n not in {'parameters.bin', 'compression_prover_key.bin'})
        for name in sorted(names):
            if name in {'parameters.bin', 'compression_prover_key.bin'} or not name.endswith(('.olean', '.ilean')):
                continue
            path = guarded(Path(directory) / name)
            info = path.lstat()
            assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
            if info.st_nlink != 1:
                continue
            raw = read(path)
            key = (len(raw), sha(raw), stat.S_IMODE(info.st_mode), info.st_uid, info.st_gid, info.st_dev)
            metadata = dict(path=str(path), bytes=len(raw), sha256=sha(raw), mode=stat.S_IMODE(info.st_mode),
                            uid=info.st_uid, gid=info.st_gid, inode=info.st_ino, device=info.st_dev,
                            atime_ns=info.st_atime_ns, mtime_ns=info.st_mtime_ns)
            if key not in anchors:
                anchors[key] = metadata
            else:
                rows.append(dict(**metadata, canonical=anchors[key]))
assert rows
plan = dict(format='core038.closed-dispatch-compiler-sharing.v1', rows=rows, closures=closures,
            controller_sha256=sha(read(Path(__file__))),
            restoration='Every raw path and byte remains. Before a historical consumer needing mutation, independent ownership/link counts or original timestamps, restore separate copies and recorded per-path mode/owner/times for both alias and canonical path. Only closed reproducible Lean compiler outputs are shared; no source, proof export, SDK, native binary or protected artifact is changed. Original failed probes remain failed.',
            validation_acceptance=False)
destination = guarded(F / 'evidence/shared-record-capacity065001-plan.json')
assert not destination.exists()
with destination.open('xb') as stream:
    stream.write((json.dumps(plan, indent=2) + '\n').encode())
    stream.flush()
    os.fsync(stream.fileno())
for row in rows:
    path, canonical = guarded(Path(row['path'])), guarded(Path(row['canonical']['path']))
    info = path.lstat()
    assert info.st_nlink == 1 and info.st_ino == row['inode']
    assert sha(read(path)) == sha(read(canonical)) == row['sha256']
    temporary = guarded(path.with_name(path.name + '.shared-record065.tmp'))
    assert not temporary.exists()
    os.link(canonical, temporary)
    os.replace(temporary, path)
    assert path.lstat().st_ino == canonical.lstat().st_ino and sha(read(path)) == row['sha256']
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
result = dict(files=len(rows), bytes_reclaimed=sum(row['bytes'] for row in rows), all_raw_paths_and_bytes_preserved=True, validation_acceptance=False)
guarded(F / 'evidence/shared-record-capacity065001-result.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
