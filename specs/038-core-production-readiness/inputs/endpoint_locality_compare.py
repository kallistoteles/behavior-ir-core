"""Compare complete originals and attribute inclusive timing without adding overlaps."""
import hashlib
import json
from pathlib import Path
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from source_manifest import verify
from phase_profile_logic import require_closed
from endpoint_compare import compare

sha = lambda data: hashlib.sha256(data).hexdigest()
load = lambda path: json.loads(read(guarded(path)))
plan = load(F / 'inputs/endpoint-locality-diagnosis-001.json')
quality = load(F / plan['quality'])
verify(R, E, quality['files_manifest'])
checks = []
for name in ['allocation-phase29-green003', 'endpoint-locality-base-prepare001',
             'endpoint-locality-base-build001', 'endpoint-locality-base-run001',
             'endpoint-locality-budget-red001', 'endpoint-locality-profile-prepare001',
             'endpoint-locality-profile-build001', 'endpoint-locality-profile-run001',
             'endpoint-locality-base-restart001', 'endpoint-locality-profile-restart001']:
    raw = read(E / name / 'receipt.json')
    after = read(E / (name + '-source-after.json'))
    require_closed(json.loads(raw), json.loads(after), {1} if 'budget-red' in name else {0})
    checks.append({'run': name, 'receipt_sha256': sha(raw), 'source_after_sha256': sha(after)})
out = guarded(P / 'endpoint-locality-runs001')
base, profile = [load(out / (label + '-run.result.json')) for label in ['base', 'profile']]
assert base['binary_sha256'] != profile['binary_sha256']
assert base['case'] == profile['case'] == plan['case']
assert base['native_result']['final_history'] == profile['native_result']['final_history']
files = compare(Path(base['root']), Path(profile['root']))
for label, value in [('base', base), ('profile', profile)]:
    restarted = load(out / (label + '-restart.result.json'))
    assert restarted['native_result']['exact_original_response']
    assert restarted['native_result']['no_append']
    assert restarted['native_result']['history'] == value['native_result']['final_history']
source = load(E / 'endpoint-locality-source-001.json')
areas = {'total'} | {row[2] for row in source['timers']}
assert all(row['area'] in areas for row in profile['trace_rows'])
stages = []
for stage in ['prepare', 'commit', 'delivery']:
    rows = {row['area']: row for row in profile['trace_rows'] if row['stage'] == stage}
    stages.append({'stage': stage, 'inclusive_areas': [
        {**rows.get(area, {'stage': stage, 'area': area, 'tag': '', 'calls': 0, 'wall_ns': 0}),
         'per_operation_average_ms': rows.get(area, {}).get('wall_ns', 0) / plan['case']['samples'] / 1e6}
        for area in sorted(areas)]})
assert all(row['calls'] == 0 for stage in stages for row in stage['inclusive_areas']
           if row['area'] in ['store.versions_for', 'store.validate_snapshot_full', 'memory.keys_at'])
result = {'format': 'core038.endpoint-locality-comparison.v1', 'checks': checks,
          'plan_sha256': sha(read(F / 'inputs/endpoint-locality-diagnosis-001.json')),
          'binary_sha256': [base['binary_sha256'], profile['binary_sha256']],
          'compiled_native_source_manifests': [base['compiled_native_source_manifest'], profile['compiled_native_source_manifest']],
          'runtime_native_source_manifest': quality['files_manifest'], 'exact_nontiming_files': files,
          'all_nontiming_files_identical': True, 'both_actual_restarts_exact_without_append': True,
          'inclusive_profile': stages, 'all_trace_rows': profile['trace_rows'],
          'raw_endpoint_observations': {v['label']: v['native_result']['samples'] for v in [base, profile]},
          'source_restoration_sha256': sha(read(E / 'endpoint-locality-source-restored-001.json')),
          'conclusions': [
              'No versions_for, full snapshot validation or key enumeration occurs inside either ordinary measured transition.',
              'Journal refresh and head clone inclusive times are small in this run; batching them is not supported as the main fix.',
              'Bundle construction, recovery replay, repeated full event copies and physical publication remain measured costs.'],
          'interpretation': 'Two diagnostic operations with instrumentation overhead and nested overlapping durations; no new p50/p95, causal savings, or production acceptance.',
          'controller_sha256': sha(read(Path(__file__))), 'whole_product_complete': False}
target = guarded(E / 'endpoint-locality-cost-001.json')
assert not target.exists()
target.write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({'identical_nontiming_files': len(files), 'both_restarts_exact': True, 'normal_source_restored': True}))
