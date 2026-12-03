"""Recheck current Native/source, complete065 package, imports and measured claims."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed
from shared_record_retain065 import validate, digest, decoded
from endpoint_baseline import validate_result

sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))
for script, args in [('shared_record_quality065.py', ['check', 'canonical-044']),
                     ('shared_record_retain065.py', ['check']),
                     ('coverage_codec_controls.py', [])]:
    subprocess.run([sys.executable, '-B', str(F / 'inputs' / script), *args], check=True)
for run in ['shared-record-retain-controls002', 'shared-record-retain-publish002',
            'shared-record-endpoint-compare001', 'shared-record-allocation-compare001']:
    require_closed(load(E / run / 'receipt.json'), load(E / (run + '-source-after.json')), {0})
package = load(P / 'shared-record-retention065002/manifest.json')
assert decoded(read(E / 'shared-record-pilot-065/manifest.json.gz')) == read(P / 'shared-record-retention065002/manifest.json')
validate(E / 'shared-record-pilot-065', package)
assert package['gzip_plan_count'] == 86
references = []
for item in load(E / 'shared-record-owner-065.json')['duplicate_archive_references'] + [dict(path='specs/038-core-production-readiness/evidence/query-evaluation-pilot-001/inputs.tar.xz')]:
    reference = load((R / item['path']).parent / 'archive-reference.json')
    assert reference['git_path'] == item['path']
    published = subprocess.check_output(reference['restore_argv'], cwd=R)
    assert (len(published), sha(published)) == (reference['bytes'], reference['sha256'])
    assert digest(reference['private_mirror']) == (reference['bytes'], reference['sha256'])
    references.append(dict(path=reference['git_path'], sha256=reference['sha256']))
baseline = package['baseline_archive_reuse']
old_manifest = read(E / 'value-normalization-pilot-001/manifest.json.gz')
assert old_manifest == subprocess.check_output(['git', 'show', baseline['git_commit'] + ':specs/038-core-production-readiness/evidence/value-normalization-pilot-001/manifest.json.gz'], cwd=R)
old = json.loads(decoded(old_manifest))
entry = next(row for row in old['entries'] if row['path'] == str(P / 'endpoint-projects/endpoint051value/endpoint.exe'))
assert digest(entry['path']) == (entry['bytes'], entry['sha256'])
reference = load(E / 'value-normalization-pilot-001/archive-reference.json')
assert reference['sha256'] == baseline['sha256']
with tarfile.open(reference['private_mirror'], 'r:xz') as tar:
    with tar.extractfile(entry['archive_member']) as stream:
        raw = stream.read(32 * 1024**2 + 1)
    assert (len(raw), sha(raw)) == (entry['bytes'], entry['sha256'])
plan = load(F / 'inputs/shared-record-endpoint-plan-065.json')
comparison = load(E / 'shared-record-endpoint-cost-065.json')
assert len(comparison['identical_original_files']) == 420
for label in ['baseline', 'candidate']:
    validate_result(comparison['cohorts'][label]['native_result'], plan['case'])
    restart = load(P / 'shared-record-endpoint065001' / (label + '-restart.result.json'))['native_result']
    assert restart['exact_original_response'] and restart['no_append']
    assert restart['history'] == comparison['cohorts'][label]['native_result']['final_history']
candidate = comparison['cohorts']['candidate']['native_result']
assert candidate['p50_ns'] == 139850419 and candidate['p95_ns'] == 152015570
assert candidate['p50_ns'] > 50000000 and candidate['p95_ns'] > 100000000
assert len(load(E / 'acceptance-allocation-065.json')['identical_original_files']) == 17
result = dict(format='core038.immutable-owner-final.v1', native_quality='evidence/current-native-quality-018.json',
              package_sha256=package['archive_sha256'], package_members=len(package['members']),
              exact_gzip_plans=86, archive_references_checked=references,
              original_files_identical=420, allocation_originals_identical=17,
              both_actual_restarts_exact=True, diagnostic_latency_target_met=False,
              source_sha256=sha(read(Path(__file__))), whole_product_complete=False,
              scope='Native/package/diagnostic rederivation only. Complete native P1-P8/Safety, original-eight/product/lifecycle and independent release remain open.')
destination = guarded(E / 'shared-record-final-065.json')
assert not destination.exists()
destination.write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
