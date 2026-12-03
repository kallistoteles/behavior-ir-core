"""Short real endpoint feedback loop; diagnostic subset passes never close production."""
import hashlib
import json
from pathlib import Path
import sys
import time

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from source_manifest import verify
from phase_profile_logic import require_closed
from endpoint_baseline import checked, command, executable_digest, validate_result
from endpoint_hash_compare import compare

sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))
plan = load(F / 'inputs/commit-cost-plan-066.json')
quality = load(E / 'current-native-quality-018.json')
verify(R, E, quality['files_manifest'])
mode = sys.argv[1]
assert mode in ['loop', 'batch']
labels = ['baseline1', 'baseline2', 'small'] if mode == 'batch' else [sys.argv[2]]
assert all(label in plan['cases'] for label in labels)
project, _ = checked(plan['baseline_project'])
build = load(project / 'build-result.json')
binary = guarded(project / 'endpoint.exe')
assert executable_digest(binary) == build['binary_sha256'] == plan['baseline_binary_sha256']
run = plan['baseline_build_run']
receipt = read(E / run / 'receipt.json'); after = read(E / (run + '-source-after.json'))
require_closed(json.loads(receipt), json.loads(after), {0})
subject = read(E / (run + '-subject.json')); reference = json.loads(receipt)['source_subject_ref']
assert (len(subject), sha(subject)) == (reference['bytes'], reference['sha256'])
assert load(E / (run + '-subject.json'))['files_manifest'] == quality['files_manifest']
out = guarded(P / 'commit-cost066-feedback001')
out.mkdir(mode=0o700, exist_ok=True)
results = {}
for label in labels:
    case = plan['cases'][label]
    root = guarded(P / 'tmp' / ('commit-cost066-' + label))
    assert not root.exists() and not guarded(out / (label + '.result.json')).exists()
    guarded(out / (label + '-controller.py')).write_bytes(read(Path(__file__)))
    start = time.monotonic_ns()
    command(out, label, [str(binary), 'run', str(root)] + [str(case[key]) for key in ['population', 'history', 'warmup', 'samples']], 60)
    native = load(root / 'result.json')
    validate_result(native, case)
    passed = native['p50_ns'] <= plan['p50_limit_ns'] and native['p95_ns'] <= plan['p95_limit_ns']
    result = dict(format='core038.commit-cost-feedback.v1', label=label, case=case,
                  native_result=native, binary_sha256=build['binary_sha256'],
                  compiled_source_manifest=quality['files_manifest'], runtime_source_manifest=quality['files_manifest'],
                  native_process_wall_ns=time.monotonic_ns() - start,
                  diagnostic_subset_within_budget=passed, controller_sha256=sha(read(Path(__file__))),
                  plan_sha256=sha(read(F / 'inputs/commit-cost-plan-066.json')),
                  scope=plan['scope'], whole_product_complete=False)
    guarded(out / (label + '.result.json')).write_text(json.dumps(result, indent=2) + '\n')
    results[label] = result
    print(json.dumps(dict(prefix='CORE066', label=label, p50_ns=native['p50_ns'], p95_ns=native['p95_ns'],
                          native_process_wall_ns=result['native_process_wall_ns'], diagnostic_subset_within_budget=passed)), flush=True)
if mode == 'batch':
    rows = compare(P / 'tmp/commit-cost066-baseline1', P / 'tmp/commit-cost066-baseline2')
    assert len(rows) == 17
    reproduced = not results['baseline1']['diagnostic_subset_within_budget'] and not results['baseline2']['diagnostic_subset_within_budget']
    control = results['small']['diagnostic_subset_within_budget']
    output = dict(format='core038.commit-cost-feedback-batch.v1', results=results,
                  identical_repeated_original_files=rows, repeated_latency_miss=reproduced,
                  small_population_control_within_budget=control, whole_product_complete=False)
    guarded(E / 'commit-cost-feedback-066.json').write_text(json.dumps(output, indent=2) + '\n')
    assert reproduced and control, 'CORE066 feedback/minimisation expectation not established'
    raise SystemExit(1)  # Actual user latency symptom remains red in both repeated full-size cases.
raise SystemExit(0 if results[labels[0]]['diagnostic_subset_within_budget'] else 1)
