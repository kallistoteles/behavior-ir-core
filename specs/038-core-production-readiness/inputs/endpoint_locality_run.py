"""Current-source two-operation feedback loop and instrumented diagnostic cohort."""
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
from endpoint_baseline import checked, command, executable_digest, validate_result

sha = lambda data: hashlib.sha256(data).hexdigest()
load = lambda path: json.loads(read(guarded(path)))
mode, label = sys.argv[1:]
assert mode in ['run', 'restart', 'budget'] and label in ['base', 'profile']
plan = load(F / 'inputs/endpoint-locality-diagnosis-001.json')
quality = load(F / plan['quality'])
verify(R, E, quality['files_manifest'])
out = guarded(P / 'endpoint-locality-runs001')
out.mkdir(mode=0o700, exist_ok=True)
project, subject = checked(plan['baseline_project'] if label == 'base' else plan['profile_project'])
build = load(project / 'build-result.json')
binary = guarded(project / 'endpoint.exe')
assert executable_digest(binary) == build['binary_sha256']
assert sha(read(project / 'subject.json')) == build['subject_sha256']
build_run = 'endpoint-locality-' + label + '-build001'
receipt = read(E / build_run / 'receipt.json')
after = read(E / (build_run + '-source-after.json'))
require_closed(json.loads(receipt), json.loads(after), {0})
built = load(E / (build_run + '-subject.json'))
if label == 'base':
    assert built['files_manifest'] == quality['files_manifest']
else:
    restored = load(E / 'endpoint-locality-source-restored-001.json')
    assert restored['all_native_inputs_match_published']
    assert built['files_manifest'] == restored['instrumented_source_manifest']
prefix = label + '-' + mode
target = guarded(out / (prefix + '.result.json'))
assert not target.exists()
if mode == 'budget':
    value = load(out / (label + '-run.result.json'))
    times = [row['complete_ns'] for row in value['native_result']['samples']]
    result = {'format': 'core038.endpoint-locality-budget.v1', 'complete_ns': times,
              'limit_ns': 100000000, 'all_within_budget': all(v <= 100000000 for v in times),
              'source_result_sha256': sha(read(out / (label + '-run.result.json'))),
              'scope': 'Two diagnostic operations; no quantile or complete product acceptance.'}
    target.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))
    raise SystemExit(0 if result['all_within_budget'] else 1)
root = guarded(P / 'tmp' / ('endpoint-locality050-' + label))
case = plan['case']
if mode == 'run':
    assert not root.exists()
    argv = [str(binary), 'run', str(root)] + [str(case[k]) for k in ['population', 'history', 'warmup', 'samples']]
else:
    assert root.is_dir()
    argv = [str(binary), 'restart', str(root)]
command(out, prefix, argv, 1200)
raw = read(root / ('result.json' if mode == 'run' else 'restart-result.json'))
native = json.loads(raw)
if mode == 'run':
    validate_result(native, case)
else:
    assert native['exact_original_response'] and native['no_append']
    assert native['history'] == load(out / (label + '-run.result.json'))['native_result']['final_history']
lines = [line[len('CORE038_TRACE '):] for line in read(out / (prefix + '.stderr.txt')).decode().splitlines() if line.startswith('CORE038_TRACE ')]
if label == 'base':
    assert not lines
    rows = []
else:
    assert len(lines) == 1
    rows = json.loads(lines[0])
    assert rows and len({(v['stage'], v['area'], v['tag']) for v in rows}) == len(rows)
    for row in rows:
        assert set(row) == {'stage', 'area', 'tag', 'calls', 'wall_ns'}
        assert row['stage'] in ['prepare', 'commit', 'delivery', 'other']
        assert type(row['calls']) is int and row['calls'] > 0
        assert type(row['wall_ns']) is int and row['wall_ns'] >= 0
    if mode == 'run':
        for stage in ['prepare', 'commit', 'delivery']:
            totals = [v for v in rows if v['stage'] == stage and v['area'] == 'total']
            assert len(totals) == 1 and totals[0]['calls'] == case['samples']
result = {'format': 'core038.endpoint-locality-run.v1', 'mode': mode, 'label': label,
          'case': case, 'root': str(root), 'binary_sha256': build['binary_sha256'],
          'compiled_native_source_manifest': built['files_manifest'],
          'runtime_native_source_manifest': quality['files_manifest'],
          'build_receipt_sha256': sha(receipt), 'native_result': native,
          'trace_rows': rows, 'plan_sha256': sha(read(F / 'inputs/endpoint-locality-diagnosis-001.json')),
          'controller_sha256': sha(read(Path(__file__))), 'whole_product_complete': False}
target.write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({'mode': mode, 'label': label, 'trace_rows': len(rows), 'complete_ns': [v['complete_ns'] for v in native.get('samples', [])]}))
