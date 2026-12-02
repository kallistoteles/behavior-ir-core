"""Lossless preservation of explicitly named obsolete published proof-record transports."""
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

BASE = 'c11213dac84b659ff6063fac7ac3b457abd4217b'
POLICY = json.loads(read(F / 'inputs/published-record-preservation-value051003.json'))
FILES = POLICY['files']
assert 0 < len(FILES) <= 180 and len(FILES) == len(set(FILES))
sha = lambda data: hashlib.sha256(data).hexdigest()

def read_transport(path):
    path = guarded(path)
    if path.exists():
        return read(path)
    with gzip.GzipFile(fileobj=io.BytesIO(read(guarded(Path(str(path) + '.gz'))))) as stream:
        raw = stream.read(32 * 1024**2 + 1)
    if len(raw) > 32 * 1024**2:
        raise ValueError('HistoricalTransportDecodeBound')
    return raw

assert not guarded(P / 'active-tree.json').exists()
stage = guarded(P / 'published-record-preservation-value051003')
stage.mkdir(mode=0o700, exist_ok=False)
guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
rows = []
for index, relative in enumerate(FILES):
    path = guarded(E / relative)
    raw = read(path)
    assert raw == subprocess.check_output(['git', 'show', BASE + ':' + str(path.relative_to(R))], cwd=R)
    st = path.lstat()
    assert stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid() and st.st_nlink == 1
    closure = None
    if '/' in relative:
        run = path.parent.name
        receipt = read_transport(E / run / 'receipt.json')
        after = read_transport(E / (run + '-source-after.json'))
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
guarded(E / 'published-record-preservation-value051003-plan.json').write_bytes(read(plan_path))
result = {'format': 'core038.endpoint-diagnosis-preservation-result.v1',
          'plan_sha256': sha(read(plan_path)), 'files_preserved': len(rows),
          'bytes_reclaimed': sum(row['bytes'] - row['gzip_bytes'] for row in rows),
          'all_original_bytes_preserved': True, 'validation_acceptance': False}
guarded(E / 'published-record-preservation-value051003-manifest.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
