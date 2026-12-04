"""Revalidate complete prior executable archives and close their name barriers."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from retention_io068 import sync_retained

sha = lambda b: hashlib.sha256(b).hexdigest()
stage = guarded(P / 'retention-repair075001')
stage.mkdir(mode=0o700, exist_ok=False)
guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
results = []
skipped = []
for path in sorted(P.iterdir()):
    if not re.fullmatch('(?:unit|test)-executable-preservation-[a-z0-9-]+', path.name):
        continue
    path = guarded(path)
    plan_path, result_path = guarded(path / 'plan.json'), guarded(path / 'result.json')
    if not plan_path.exists() or not result_path.exists():
        skipped.append(path.name)
        continue
    plan_raw, result_raw = read(plan_path), read(result_path)
    plan, result = json.loads(plan_raw), json.loads(result_raw)
    assert result['all_original_bytes_preserved'] is True
    controller_path = guarded(path / 'controller.py')
    assert sha(read(controller_path)) == plan['controller_sha256']
    encoded_rows = {row['path']: row for row in result['rows']}
    retained = [plan_path, result_path, controller_path]
    raw_bytes = 0
    for row in plan['rows']:
        payload = guarded(Path(row['gzip_path']))
        assert payload.parent == path
        encoded = read(payload)
        expected = encoded_rows[row['path']]
        assert (len(encoded), sha(encoded)) == (expected['gzip_bytes'], expected['gzip_sha256'])
        with gzip.GzipFile(fileobj=io.BytesIO(encoded)) as stream:
            raw = stream.read(32 * 1024**2 + 1)
        assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
        assert len(raw) <= 32 * 1024**2
        raw_bytes += len(raw)
        retained.append(payload)
    assert set(encoded_rows) == {row['path'] for row in plan['rows']}
    sync_retained(retained, [path, path.parent])
    results.append(dict(stage=path.name, plan_sha256=sha(plan_raw), result_sha256=sha(result_raw),
        complete_files=len(plan['rows']), complete_raw_bytes_reverified=raw_bytes,
        complete_gzip_payloads_and_mapping_and_directory_names_synced=True))

# Preserve the exact old policy bytes as well as each plan. The first policy
# was reconstructed byte-for-byte and verified against its frozen SHA before
# this repair; the second remains the current declared policy.
policies = []
for label in ['001', '002']:
    path = guarded(P / ('closed-extraction-cache075' + label))
    plan = json.loads(read(path / 'plan.json'))
    target = guarded(path / 'policy.json')
    raw = read(target) if target.exists() else read(F / 'inputs/extraction-cache-policy075.json')
    assert sha(raw) == plan['policy_sha256']
    if not target.exists():
        with target.open('xb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
    sync_retained([target, path / 'plan.json', path / 'controller.py'], [path, path.parent])
    policies.append(dict(stage=path.name, policy_sha256=sha(raw), complete_original_policy_retained=True))

value = dict(format='core038.retention-barrier-repair075.v1', archives=results, skipped_incomplete_stages=skipped,
    archive_count=len(results), complete_files_reverified=sum(row['complete_files'] for row in results),
    complete_raw_bytes_reverified=sum(row['complete_raw_bytes_reverified'] for row in results),
    policies=policies, original_failure_statuses_unchanged=True,
    scope='Full independently decoded/hash-checked prior executable-cache payloads, original mappings and namespace barriers. No new deletion, source/proof/quality/product acceptance.',
    whole_product_complete=False)
assert value['archive_count'] > 0
out = guarded(E / 'retention-barrier-repair-075.json')
assert not out.exists()
out.write_text(json.dumps(value, indent=2) + '\n')
print(json.dumps({key: value[key] for key in ['archive_count', 'complete_files_reverified', 'complete_raw_bytes_reverified', 'whole_product_complete']}))
