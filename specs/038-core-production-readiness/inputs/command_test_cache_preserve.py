"""Losslessly compress explicitly pinned closed owned library cache files."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed

sha = lambda raw: hashlib.sha256(raw).hexdigest()
label = sys.argv[1]
assert re.fullmatch('[a-z0-9-]+', label)
policy_path = guarded(F / 'inputs' / ('command-test-cache-preservation-' + label + '.json'))
policy = json.loads(read(policy_path))
assert not guarded(P / 'active-tree.json').exists()
run = policy['closed_run']
assert re.fullmatch('[a-z0-9-]+', run)
receipt = read(E / run / 'receipt.json')
after = read(E / (run + '-source-after.json'))
require_closed(json.loads(receipt), json.loads(after), {0})
assert 0 < len(policy['files']) <= 20
stage = guarded(P / ('command-test-cache-preservation-' + label))
stage.mkdir(mode=0o700, exist_ok=False)
guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
guarded(stage / 'policy.json').write_bytes(read(policy_path))
source_names = subprocess.check_output(['rg', '--files', 'crates', '-g', '*.rs'], cwd=R, text=True).splitlines()
test_targets = {Path(name).stem for name in source_names if '/tests/' in name}
rows = []
for index, expected in enumerate(policy['files']):
    rel = Path(expected['path'])
    assert str(rel.parent) == 'target/debug/deps'
    assert re.fullmatch(r'[a-z][a-z0-9_]*-[a-f0-9]+', rel.name)
    assert rel.name.rsplit('-', 1)[0].startswith('behavior_') or rel.name.rsplit('-', 1)[0] in test_targets
    assert '3c84244afc5e1a4f' not in rel.name
    path = guarded(P / rel)
    raw = read(path)
    st = path.lstat()
    assert raw.startswith(b'\x7fELF') and st.st_mode & 0o111
    assert stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid() and st.st_nlink == 1
    assert (len(raw), sha(raw)) == (expected['bytes'], expected['sha256'])
    rows.append({**expected, 'mode': stat.S_IMODE(st.st_mode), 'uid': st.st_uid, 'gid': st.st_gid,
                 'inode': st.st_ino, 'device': st.st_dev, 'atime_ns': st.st_atime_ns, 'mtime_ns': st.st_mtime_ns, 'gzip_path': str(stage / (str(index) + '.gz'))})
plan = {'format': 'core038.closed-library-preservation.v1', 'rows': rows,
        'controller_sha256': sha(read(Path(__file__))), 'policy_sha256': sha(read(policy_path)),
        'closure_receipt_sha256': sha(receipt), 'closure_source_after_sha256': sha(after),
        'restoration': 'Restore each exact private-root-relative raw path from its complete standard gzip with recorded bytes/SHA/mode/owner before historical raw-only consumers. These are closed reproducible test executable caches; restore recorded per-path times before a historical consumer needing them. Normal executables, QA/probe library3c84244afc5e1a4f, semantic sources, proof exports, SDKs and protected artifacts remain untouched.'}
plan_path = guarded(stage / 'plan.json')
plan_path.write_text(json.dumps(plan, indent=2) + '\n')
results = []
for row in rows:
    path = guarded(P / row['path'])
    raw = read(path)
    assert sha(raw) == row['sha256'] and path.lstat().st_ino == row['inode']
    encoded = gzip.compress(raw, compresslevel=1, mtime=0)
    target = guarded(Path(row['gzip_path']))
    with target.open('xb') as stream:
        stream.write(encoded)
        stream.flush()
        os.fsync(stream.fileno())
    with gzip.GzipFile(fileobj=io.BytesIO(read(target))) as stream:
        decoded = stream.read(32 * 1024**2 + 1)
    assert decoded == raw
    st = path.lstat()
    assert (st.st_ino, st.st_dev, st.st_nlink) == (row['inode'], row['device'], 1)
    path.unlink()
    results.append({'path': row['path'], 'gzip_bytes': len(encoded), 'gzip_sha256': sha(encoded)})
guarded(E / ('command-test-cache-preservation-' + label + '-plan.json')).write_bytes(read(plan_path))
result = {'format': 'core038.closed-library-preservation-result.v1', 'rows': results,
          'plan_sha256': sha(read(plan_path)), 'all_original_bytes_preserved': True,
          'bytes_reclaimed': sum(row['bytes'] for row in rows) - sum(row['gzip_bytes'] for row in results)}
guarded(E / ('command-test-cache-preservation-' + label + '-manifest.json')).write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
