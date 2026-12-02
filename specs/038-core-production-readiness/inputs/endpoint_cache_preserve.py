"""Compress four explicitly named closed release-library caches without losing bytes."""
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
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed

sha = lambda data: hashlib.sha256(data).hexdigest()
FILES = {
    'libbehavior_core-8a2bf0342b15e4e5.rlib': 'cef21ee34ccb39d3bb9c49e48b5ccef5e2b31ddb25b4b020536a0642412e4eab',
    'libbehavior_core-5fa087bfaf0f5ec6.rlib': 'cfaf0a78b4b80fced6f249b4ba7fd20965b2658fff5b70ff891ddae5f1d74718',
    'libbehavior_core-5a732d045155b101.rlib': 'd6976a941d71cfbf111acf44be8ade45ae171c6ef0a668f5e5af811a27b56151',
    'libbehavior_core-1b6154fe01912717.rlib': '02e265fbabe970f7f2c2149ca5a0553809c94e056c2ec5ef0167422d4dbdabff',
}
assert not guarded(P / 'active-tree.json').exists()
receipt = read(E / 'canonical-037/receipt.json')
after = read(E / 'canonical-037-source-after.json')
require_closed(json.loads(receipt), json.loads(after), {0})
stage = guarded(P / 'endpoint-release-cache-preservation001')
stage.mkdir(mode=0o700, exist_ok=False)
guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
rows = []
for name, expected in FILES.items():
    path = guarded(P / 'target/release/deps' / name)
    raw = read(path)
    st = path.lstat()
    assert sha(raw) == expected and stat.S_ISREG(st.st_mode)
    assert st.st_uid == os.getuid() and st.st_nlink == 1
    rows.append({'path': str(path), 'bytes': len(raw), 'sha256': expected,
                 'mode': stat.S_IMODE(st.st_mode), 'uid': st.st_uid, 'gid': st.st_gid,
                 'inode': st.st_ino, 'device': st.st_dev,
                 'gzip_path': str(stage / (name + '.gz'))})
plan = {'format': 'core038.closed-release-cache-preservation.v1', 'rows': rows,
        'controller_sha256': sha(read(Path(__file__))), 'receipt_sha256': sha(receipt),
        'source_after_sha256': sha(after),
        'restoration': 'Restore each exact original path from its complete standard gzip with recorded bytes/SHA/mode/owner before old raw-library consumers. Cargo may otherwise rebuild these caches from retained source and locked tools. Normal applications, current QA libraries, all source/proof exports, SDKs and protected artifacts are untouched.'}
plan_path = guarded(stage / 'plan.json')
plan_path.write_text(json.dumps(plan, indent=2) + '\n')
results = []
for row in rows:
    path = guarded(Path(row['path']))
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
    assert path.lstat().st_nlink == 1 and path.lstat().st_ino == row['inode']
    path.unlink()
    results.append({'path': row['path'], 'gzip_bytes': len(encoded), 'gzip_sha256': sha(encoded)})
guarded(E / 'endpoint-release-cache-preservation001-plan.json').write_bytes(read(plan_path))
result = {'format': 'core038.closed-release-cache-preservation-result.v1', 'rows': results,
          'plan_sha256': sha(read(plan_path)), 'all_original_bytes_preserved': True,
          'cache_bytes_reclaimed': sum(row['bytes'] for row in rows) - sum(row['gzip_bytes'] for row in results)}
guarded(E / 'endpoint-release-cache-preservation001-manifest.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
