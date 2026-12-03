"""Fresh bounded feedback loop for complete acceptance-product costs."""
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


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(read(guarded(path)))


def closed(run, codes):
    receipt = read(E / run / 'receipt.json')
    after = read(E / (run + '-source-after.json'))
    require_closed(json.loads(receipt), json.loads(after), codes)
    return dict(run=run, receipt_sha256=sha(receipt), source_after_sha256=sha(after))


def main():
    mode, label = sys.argv[1:]
    assert mode in ['run', 'budget']
    plan_path = F / 'inputs/acceptance-products-plan-064.json'
    plan = load(plan_path)
    assert label in plan['repeat_labels']
    quality = load(F / plan['quality'])
    verify(R, E, quality['files_manifest'])
    closed(quality['run'], {0})
    project, subject = checked(plan['project'])
    build = load(project / 'build-result.json')
    built = load(E / (plan['build_run'] + '-subject.json'))
    build_closure = closed(plan['build_run'], {0})
    assert built['files_manifest'] == quality['files_manifest']
    assert sha(read(project / 'subject.json')) == build['subject_sha256']
    binary = guarded(project / 'endpoint.exe')
    assert executable_digest(binary) == build['binary_sha256'] == plan['binary_sha256']
    out = guarded(P / 'acceptance-products064001')
    out.mkdir(mode=0o700, exist_ok=True)
    target = guarded(out / (label + '-' + mode + '.json'))
    assert not target.exists()
    if mode == 'run':
        root = guarded(P / 'tmp' / ('acceptance-products064-' + label))
        assert not root.exists()
        case = plan['case']
        argv = [str(binary), 'run', str(root)] + [str(case[k]) for k in ['population', 'history', 'warmup', 'samples']]
        command(out, label, argv, 300)
        raw = read(root / 'result.json')
        native = json.loads(raw)
        validate_result(native, case)
        result = dict(format='core038.acceptance-products-run.v1', label=label, root=str(root),
                      native_result=native, native_result_sha256=sha(raw),
                      binary_sha256=build['binary_sha256'], build_closure=build_closure,
                      compiled_source_manifest=built['files_manifest'], runtime_source_manifest=quality['files_manifest'],
                      controller_sha256=sha(read(Path(__file__))), plan_sha256=sha(read(plan_path)),
                      scope=plan['scope'], whole_product_complete=False)
        target.write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(dict(label=label, complete_ns=[row['complete_ns'] for row in native['samples']],
                              whole_product_complete=False)))
    else:
        run_closure = closed('acceptance-products-' + label + '-run001', {0})
        original = guarded(out / (label + '-run.json'))
        result = load(original)
        assert result['plan_sha256'] == sha(read(plan_path))
        assert result['controller_sha256'] == sha(read(Path(__file__)))
        raw = read(Path(result['root']) / 'result.json')
        assert sha(raw) == result['native_result_sha256'] and json.loads(raw) == result['native_result']
        times = [row['complete_ns'] for row in result['native_result']['samples']]
        passed = all(value <= plan['diagnostic_limit_ns'] for value in times)
        verdict = dict(format='core038.acceptance-products-budget.v1', label=label, complete_ns=times,
                       limit_ns=plan['diagnostic_limit_ns'], all_within_budget=passed,
                       source_result_sha256=sha(read(original)), run_closure=run_closure,
                       scope=plan['scope'], whole_product_complete=False)
        target.write_text(json.dumps(verdict, indent=2) + '\n')
        print(json.dumps(verdict))
        raise SystemExit(0 if passed else 1)


if __name__ == '__main__':
    main()
