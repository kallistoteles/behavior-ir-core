"""Lossless full preservation of explicitly qualified closed owned extraction caches."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import resource
import stat
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from retention_io068 import sync_retained

resource.setrlimit(resource.RLIMIT_CPU, (180, 180))
resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2, 512 * 1024**2))
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
assert not guarded(P / 'active-tree.json').exists()
sha = lambda b: hashlib.sha256(b).hexdigest()
policy_raw = read(F / 'inputs/extraction-cache-policy075.json')
policy = json.loads(policy_raw)
assert 0 < len(policy['files']) <= 128
label = sys.argv[1] if len(sys.argv) > 1 else '001'
assert re.fullmatch('[0-9]{3}', label)
stage = guarded(P / ('closed-extraction-cache075' + label))
stage.mkdir(mode=0o700, exist_ok=False)
guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
with guarded(stage / 'policy.json').open('xb') as stream:
    stream.write(policy_raw)
    stream.flush()
    os.fsync(stream.fileno())
rows = []
for i, row in enumerate(policy['files']):
    rel = Path(row['path'])
    assert len(rel.parts) == 3 and rel.parts[0] == 'typing-extractions'
    assert re.fullmatch('[a-zA-Z0-9]+', rel.parts[1])
    assert rel.parts[2] in ['behavior_core.llbc', 'link-smoke']
    closure = row['closure']
    receipt_path = guarded(E / closure['run'] / 'receipt.json')
    if receipt_path.exists():
        rr = read(receipt_path)
    else:
        with gzip.GzipFile(fileobj=io.BytesIO(read(receipt_path.with_suffix('.json.gz')))) as stream:
            rr = stream.read(32 * 1024**2 + 1)
        assert len(rr) <= 32 * 1024**2
    ar = read(E / (closure['run'] + '-source-after.json'))
    r, a = json.loads(rr), json.loads(ar)
    assert (sha(rr), sha(ar)) == (closure['receipt_sha256'], closure['source_after_sha256'])
    assert r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and a['source_unchanged']
    assert (r['exit_code'], r['stop_reason']) == (closure['exit_code'], closure['stop_reason'])
    path = guarded(P / rel)
    st = path.lstat()
    assert stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid() and st.st_nlink == 1
    raw = read(path)
    assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
    rows.append(dict(**row, gzip_path=str(stage / (str(i) + '.gz')), inode=st.st_ino,
        device=st.st_dev, mode=stat.S_IMODE(st.st_mode), uid=st.st_uid, gid=st.st_gid,
        mtime_ns=st.st_mtime_ns, atime_ns=st.st_atime_ns))
plan = dict(format='core038.closed-extraction-cache075.v1', rows=rows,
    controller_sha256=sha(read(Path(__file__))), policy_sha256=sha(policy_raw),
    restoration='Before historical raw-only consumers restore the complete original bytes to each exact path from its full standard gzip. Verify bytes/SHA/mode/owner and restore timestamps. All producer failures retain their original meaning; this cleanup establishes no proof or test acceptance.')
plan_path = guarded(stage / 'plan.json')
plan_path.write_text(json.dumps(plan, indent=2) + '\n')
saved = []
for row in rows:
    path = guarded(P / row['path'])
    raw = read(path)
    assert sha(raw) == row['sha256']
    encoded = gzip.compress(raw, compresslevel=1, mtime=0)
    target = guarded(Path(row['gzip_path']))
    with target.open('xb') as stream:
        stream.write(encoded)
        stream.flush()
        os.fsync(stream.fileno())
    with gzip.GzipFile(fileobj=io.BytesIO(read(target))) as stream:
        assert stream.read(32 * 1024**2 + 1) == raw
    sync_retained([target, plan_path], [stage, stage.parent])
    st = path.lstat()
    assert (st.st_ino, st.st_dev, st.st_nlink) == (row['inode'], row['device'], 1)
    assert sha(read(path)) == row['sha256']
    path.unlink()
    saved.append(dict(path=row['path'], gzip_bytes=len(encoded), gzip_sha256=sha(encoded)))
guarded(E / ('closed-extraction-cache075-' + label + '-plan.json')).write_bytes(read(plan_path))
result = dict(format='core038.closed-extraction-cache075-result.v1', files=len(rows), rows=saved,
    net_bytes_reclaimed=sum(row['bytes'] for row in rows) - sum(row['gzip_bytes'] for row in saved),
    full_originals_retained=True, validation_acceptance=False)
guarded(E / ('closed-extraction-cache075-' + label + '-result.json')).write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({key: value for key, value in result.items() if key != 'rows'}))
