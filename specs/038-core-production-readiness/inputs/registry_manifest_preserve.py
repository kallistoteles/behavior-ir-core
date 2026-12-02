"""Lossless preservation of explicitly named obsolete published source manifests."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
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

BASE = '17889804721342ca4c66002d6ec0c1fb51f14e8d'
FILES = ['source-inputs-1aa552845b622f055326054386fe060e655d20978868a134242c44303c3664a9.json', 'source-inputs-5cb0afa24447d9ec3c48d383b4bd2813af33e942a6637526df38a8ff270bab4d.json', 'source-inputs-bb61ce575d3c85ce34a50553412ac0c7f8176d9c6e5bcb81a674c58268f6ec2e.json', 'source-inputs-c33f517a13c0b9e6d0cddf0c58d13cbf11b59f7c98d9356a24920d2f6e0d1469.json', 'source-inputs-ce8e4f943c512ac57d145e30904c2b909b92bc1b4107ca2cb50eea353381faa7.json', 'source-inputs-f8d28a6829ded6e1ff840b63138fbfa88d6ed94c27b6e177e71334113a70433a.json']
sha = lambda data: hashlib.sha256(data).hexdigest()

assert not guarded(P / 'active-tree.json').exists()
stage = guarded(P / 'registry-manifest-preservation057001')
stage.mkdir(mode=0o700, exist_ok=False)
guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
rows = []
for index, relative in enumerate(FILES):
    path = guarded(E / relative)
    raw = read(path)
    assert raw == subprocess.check_output(['git', 'show', BASE + ':' + str(path.relative_to(R))], cwd=R)
    st = path.lstat()
    assert stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid() and st.st_nlink == 1
    assert path.name not in {'source-inputs-50a999adf14bd18b9b6e2f466f60b02c753a95d7aa1c7bc0bb29ee44be6fcbd9.json', 'source-inputs-bfbccaf3970d5c4e84712058b693b1cfa49266e497c53653b34d351c25ff4539.json', 'source-inputs-2843e4005ab43ca668ea812fb0e6c40e43de686004421d39add56d5274577673.json'}
    assert sha(raw) == path.name[len('source-inputs-'):-5]
    closure = None
    if '/' in relative:
        run = path.parent.name
        receipt = read(E / run / 'receipt.json')
        after = read(E / (run + '-source-after.json'))
        require_closed(json.loads(receipt), json.loads(after), {0, 1})
        closure = {'run': run, 'receipt_sha256': sha(receipt), 'source_after_sha256': sha(after)}
    encoded = gzip.compress(raw, compresslevel=9, mtime=0)
    with gzip.GzipFile(fileobj=io.BytesIO(encoded)) as stream:
        assert stream.read(32 * 1024**2 + 1) == raw
    before = guarded(stage / (str(index) + '-before.bin'))
    prepared = guarded(stage / (str(index) + '.gz'))
    before.write_bytes(raw)
    prepared.write_bytes(encoded)
    target = guarded(Path(str(path) + '.gz'))
    if target.exists():
        with gzip.GzipFile(fileobj=io.BytesIO(read(target))) as stream:
            assert stream.read(32 * 1024**2 + 1) == raw
        encoded = read(target)
        prepared.write_bytes(encoded)
    rows.append({'path': str(path.relative_to(R)), 'gzip_path': str(target.relative_to(R)),
                 'bytes': len(raw), 'sha256': sha(raw), 'gzip_bytes': len(encoded),
                 'gzip_sha256': sha(encoded), 'mode': stat.S_IMODE(st.st_mode),
                 'before': str(before), 'prepared': str(prepared), 'closure': closure})
plan = {'format': 'core038.endpoint-diagnosis-preservation.v1', 'published_commit': BASE,
        'controller_sha256': sha(read(Path(__file__))), 'rows': rows,
        'restoration': 'Restore each exact raw path from its complete standard gzip with recorded byte count, SHA and mode before historical consumers. Private full originals remain. All failures and results retain their original meaning; no validation acceptance follows.'}
plan_path = guarded(stage / 'plan.json')
plan_path.write_text(json.dumps(plan, indent=2) + '\n')
for row in rows:
    path, target = guarded(R / row['path']), guarded(R / row['gzip_path'])
    assert sha(read(path)) == row['sha256']
    target.write_bytes(read(Path(row['prepared'])))
    os.chmod(target, row['mode'])
    with gzip.GzipFile(fileobj=io.BytesIO(read(target))) as stream:
        restored = stream.read(32 * 1024**2 + 1)
    assert (len(restored), sha(restored)) == (row['bytes'], row['sha256'])
    path.unlink()
guarded(E / 'registry-manifest-preservation057001-plan.json').write_bytes(read(plan_path))
result = {'format': 'core038.endpoint-diagnosis-preservation-result.v1',
          'plan_sha256': sha(read(plan_path)), 'files_preserved': len(rows),
          'bytes_reclaimed': sum(row['bytes'] - row['gzip_bytes'] for row in rows),
          'all_original_bytes_preserved': True, 'validation_acceptance': False}
guarded(E / 'registry-manifest-preservation057001-manifest.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
