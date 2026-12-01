"""Share three identical checker binaries from closed reference-model runs."""
import hashlib
import json
import os
import stat
import sys
from pathlib import Path

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039/reference-model-checks')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from endpoint_baseline import executable_digest
from phase_profile_logic import require_closed

sha = lambda raw: hashlib.sha256(raw).hexdigest()
cases = [('proof2', 'reference-model-proof002', 0),
         ('benign', 'reference-model-benign001', 0),
         ('wrong-root', 'reference-model-wrong-root001', 1)]
expected = '67cc9935885df98a1da699db3fa39f6a136c3e50289560e5f37d40b4e0bff733'
rows = []
for case, run, code in cases:
    receipt_raw = read(guarded(E / run / 'receipt.json'))
    after_raw = read(guarded(E / (run + '-source-after.json')))
    require_closed(json.loads(receipt_raw), json.loads(after_raw), {code})
    path = guarded(P / case / 'compiled/kernel-literal-replay')
    st = path.lstat()
    assert stat.S_ISREG(st.st_mode) and st.st_nlink == 1
    assert st.st_size == 119778536 and executable_digest(path) == expected
    rows.append({'path': str(path), 'bytes': st.st_size,
                 'allocated_bytes': st.st_blocks * 512, 'inode_before': st.st_ino,
                 'device': st.st_dev, 'uid': st.st_uid, 'gid': st.st_gid,
                 'mode': stat.S_IMODE(st.st_mode), 'sha256': expected,
                 'receipt_sha256': sha(receipt_raw), 'source_after_sha256': sha(after_raw)})
base = rows[0]
for row in rows:
    assert all(row[k] == base[k] for k in ['bytes', 'device', 'uid', 'gid', 'mode', 'sha256'])
plan = guarded(E / 'cleanup119-plan.json')
result = guarded(E / 'cleanup119-manifest.json')
assert not plan.exists() and not result.exists()
plan.write_text(json.dumps({'format': 'core038.identical-checker-sharing.v1',
    'controller_sha256': sha(read(guarded(Path(__file__)))), 'rows': rows,
    'scope': 'Only identical closed regular checker executables; all logical paths, bytes, modes and ownership remain. No proof evidence or partial failed binary is removed.'}, indent=2) + '\n')
# The immutable qualification ledger exists before the first replacement.
canonical = guarded(Path(base['path']))
for row in rows[1:]:
    path = guarded(Path(row['path']))
    st = path.lstat()
    assert st.st_ino == row['inode_before'] and st.st_nlink == 1
    assert executable_digest(path) == expected and executable_digest(canonical) == expected
    temp = guarded(path.with_name('kernel-literal-replay.share119'))
    assert not temp.exists()
    os.link(canonical, temp)
    os.replace(temp, path)
for row in rows:
    path = guarded(Path(row['path']))
    st = path.lstat()
    assert st.st_ino == base['inode_before'] and st.st_nlink == 3
    assert stat.S_IMODE(st.st_mode) == row['mode']
    assert (st.st_uid, st.st_gid, st.st_dev) == (row['uid'], row['gid'], row['device'])
    assert executable_digest(path) == expected
out = {'format': 'core038.identical-checker-sharing-result.v1',
       'plan_sha256': sha(read(plan)), 'copies_shared': 2,
       'allocated_bytes_reclaimed': sum(row['allocated_bytes'] for row in rows[1:]),
       'all_paths_and_bytes_preserved': True}
result.write_text(json.dumps(out, indent=2) + '\n')
ledger = guarded(E / 'ARCHIVE.md')
ledger.write_text(read(ledger).decode() + '\nSharing119 preserves three closed identical reference-checker executables as one inode. Qualification precedes replacement in cleanup119-plan.json; cleanup119-manifest.json records the result. Proof exports, logs, source and the partial quota-failed executable remain intact.\n')
print(json.dumps(out))
