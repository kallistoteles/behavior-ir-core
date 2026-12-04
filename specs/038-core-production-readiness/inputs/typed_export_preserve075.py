"""Preserve seven closed published typed-export blobs in full before retiring copies."""
import hashlib
import json
import os
from pathlib import Path
import resource
import stat
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from retention_io068 import sync_retained

resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2, 512 * 1024**2))
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
assert not guarded(P / 'active-tree.json').exists()
base = '4917d55b450437ab7e0d99ee743eb690f2933f31'
git = '/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git'
names = [
    '5a44fb878bb565ef756d41a783bd8e5dd7ee3565a616575bf2fa863b37bfc473.gz',
    '0b99a9a48cd4006186b98d89662c2122f7b205ffef9114814953698cb37047d4.gz',
    '2beb7eb1bee099a2205da521a2d9ca6c28012de47ca1a0b3b1d082ab0df4ce37.gz',
    'b9dba40720dd8b6891814206fbaa219202d651c2e098cda7aa35c0bc120a1b76.gz',
    '82dde9386aebc2717a571fc11990c4cc555a258974438873cee021ca31def801.gz',
    'a02947810991420ec36e128bd28d621aa41cd952ce564d279e939b2fbfe253ef.gz',
    'a171bd95fa33eb6860fcfa0324372288f2eccb044be9803141fa463ae6540f32.gz',
]
stage = guarded(P / 'typed-export-retention075002')
stage.mkdir(mode=0o700, exist_ok=False)
guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
rows = []
for name in names:
    path = guarded(F / 'evidence/typing-owner-001/blobs' / name)
    raw = read(path)
    st = path.lstat()
    assert stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid() and st.st_nlink == 1
    original = subprocess.check_output([git, '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
        'show', base + ':' + str(path.relative_to(R))], cwd=R, timeout=10)
    assert original == raw
    rows.append(dict(path=str(path.relative_to(R)), bytes=len(raw),
        sha256=hashlib.sha256(raw).hexdigest(), private_copy=str(stage / name),
        mode=stat.S_IMODE(st.st_mode), uid=st.st_uid, gid=st.st_gid,
        inode=st.st_ino, device=st.st_dev))
plan = dict(format='core038.closed-typed-export-retention075.v2', source_commit=base, rows=rows,
    restoration='Before historical raw-only consumers restore each exact original gzip path from the complete private copy or exact Git blob; verify bytes/SHA/mode/owner. No export content is summarized or discarded.',
    all_full_originals_retained=True, whole_product_complete=False)
plan_path = guarded(stage / 'plan.json')
plan_path.write_text(json.dumps(plan, indent=2) + '\n')
for row in rows:
    path = guarded(R / row['path'])
    raw = read(path)
    assert hashlib.sha256(raw).hexdigest() == row['sha256']
    target = guarded(Path(row['private_copy']))
    with target.open('xb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    assert read(target) == raw
    sync_retained([target, plan_path], [stage, stage.parent])
    st = path.lstat()
    assert (st.st_ino, st.st_dev, st.st_nlink) == (row['inode'], row['device'], 1)
    path.unlink()
guarded(F / 'evidence/remaining-typed-export-retention-075.json').write_bytes(read(plan_path))
print(json.dumps(dict(files=len(rows), bytes_reclaimed=sum(row['bytes'] for row in rows), full_originals_retained=True)))
