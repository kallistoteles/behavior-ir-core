"""Qualify and sync the complete older executable archive using its actual schema."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from retention_io068 import sync_retained

sha = lambda b: hashlib.sha256(b).hexdigest()
stage = guarded(P / 'legacy-retention-repair075001')
stage.mkdir(mode=0o700, exist_ok=False)
guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
root = guarded(P / 'test-executable-preservation-eval052001')
plan_raw = read(root / 'plan.json')
plan = json.loads(plan_raw)
assert plan_raw == read(E / 'test-executable-preservation-eval052001-plan.json')
result_path = guarded(E / 'test-executable-preservation-eval052001-result.json')
result = json.loads(read(result_path))
assert result['all_original_bytes_preserved'] and result['files'] == len(plan['rows']) == 20
receipt_path = guarded(E / 'evaluation-typing-proof001/receipt.json')
if receipt_path.exists():
    raw = read(receipt_path)
else:
    with gzip.GzipFile(fileobj=io.BytesIO(read(receipt_path.with_suffix('.json.gz')))) as stream:
        raw = stream.read(32 * 1024**2 + 1)
    assert len(raw) <= 32 * 1024**2
assert sha(raw) == plan['closed_failure_receipt_sha256']
r = json.loads(raw)
assert r['stop_reason'] == 'CacheGrowthLimit' and r['tree_empty'] and r['group_empty'] and not r['leftovers_killed']
assert json.loads(read(E / 'evaluation-typing-proof001-source-after.json'))['source_unchanged']
paths = [guarded(root / 'plan.json')]
for row in plan['rows']:
    path = guarded(Path(row['gzip_path']))
    assert path.parent == root
    encoded = read(path)
    assert (len(encoded), sha(encoded)) == (row['gzip_bytes'], row['gzip_sha256'])
    with gzip.GzipFile(fileobj=io.BytesIO(encoded)) as stream:
        decoded = stream.read(32 * 1024**2 + 1)
    assert len(decoded) <= 32 * 1024**2
    assert (len(decoded), sha(decoded)) == (row['bytes'], row['sha256'])
    paths.append(path)
sync_retained(paths, [root, root.parent])
sync_retained([result_path, E / 'test-executable-preservation-eval052001-plan.json'], [E])
value = dict(format='core038.legacy-retention-repair075.v1', stage=root.name,
    complete_files_reverified=20, complete_raw_bytes_reverified=sum(row['bytes'] for row in plan['rows']),
    plan_sha256=sha(plan_raw), original_failed_receipt_sha256=sha(raw),
    correction='The earlier repair excluded this complete legacy archive because it has no newer private controller/result files. Its actual original public result and full encoded/decoded identities are now verified; missing newer-format files do not establish incompleteness.',
    full_payloads_mapping_and_namespace_synced=True, original_failure_status_unchanged=True,
    no_deletion=True, whole_product_complete=False)
out = guarded(E / 'legacy-retention-repair-075.json')
assert not out.exists()
out.write_text(json.dumps(value, indent=2) + '\n')
print(json.dumps(value))
