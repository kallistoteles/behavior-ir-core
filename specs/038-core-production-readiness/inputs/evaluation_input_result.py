"""Rederive independent schema composition; never infer native or release closure."""
import hashlib
import json
from pathlib import Path
import re
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from command_scalar_result import closure
from command_construction_result import complete_export
from evaluation_input_control import CASES, TARGET_MODULES
from endpoint_baseline import executable_digest

CONTROL_RUNS = ['evaluation-input-control-formal-lookup001', 'evaluation-input-control-omit-current001', 'evaluation-input-control-drop-outer001', 'evaluation-input-control-field-name001', 'evaluation-input-control-weak-root001', 'evaluation-input-control-axiom-root001']
RUNS = {
    'allocation-phase37-red001': 1, 'allocation-phase37-green001': 0,
    **{f'evaluation-input-development{i:03d}': 0 if i in [3, 5] else 1 for i in range(1, 6)},
    'evaluation-input-proof003': 0, 'evaluation-input-benign001': 0,
    **{run: 0 for run in CONTROL_RUNS},
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(read(guarded(path)))


def derive():
    closed = [closure(run, code) for run, code in RUNS.items()]
    roots = load(F / 'inputs/evaluation-input-roots.json')
    assert len(roots) == 23
    proofs = []
    for run, name, benign in [('evaluation-input-proof003', 'input062proof003', False),
                              ('evaluation-input-benign001', 'input062benign001', True)]:
        work = P / 'registry-construction-checks' / name
        result, subject = load(work / 'check/result.json'), load(work / 'subject.json')
        assert result['status'] == 'proved_for_declared_subject' and result['expected_roots'] == roots
        assert len(result['audit']) == 23 and result['export_policy']['declaration_count'] == 4627
        assert result['all_imported_constants_rechecked'] is False
        assert set(result['export_policy']['axioms']) <= {'Classical.choice', 'Quot.sound', 'propext'}
        assert result['literal_replay_control']['rejection_exit_code'] == 1
        assert all(row['exit_code'] == (1 if row['label'] == 'fresh-kernel-wrong-proof' else 0)
                   for row in result['commands'])
        assert any(row['label'] == 'fresh-kernel' for row in result['commands'])
        assert sha(complete_export(work / 'check/export-roots/stdout.txt')) == result['export_sha256']
        assert sha(complete_export(work / 'check/wrong-root-proof.jsonl')) == result['literal_replay_control']['wrong_proof_sha256']
        assert sha(read(work / 'project/KernelLiteralReplay.lean')) == result['literal_replay_control']['source_sha256']
        assert sha(read(work / 'project/KernelLiteralReplay.c')) == result['literal_replay_control']['c_source_sha256']
        for row in subject['sources']:
            relative = row['module'].replace('.', '/') + '.lean'
            raw, expected = read(work / 'project' / relative), read(F / 'model' / relative)
            if benign and row['module'] == 'Core038.EvaluationInputs':
                expected += b'\n-- Benign input proof-source change; all independent expected roots are unchanged.\n'
            assert raw == expected and (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
            assert result['source_sha256'][row['module']] == row['sha256']
        proofs.append(dict(run=run, work=name, roots=23, selected_declarations=4627,
            result_sha256=sha(read(work / 'check/result.json')), invalid_proof_rejected=True))
    controls = []
    for run, (case, (name, expected)) in zip(CONTROL_RUNS, CASES.items(), strict=True):
        stage, work = P / 'evaluation-input-controls' / name, P / 'registry-construction-checks' / name
        row = load(stage / 'result.json')
        assert row['complete'] and (row['case'], row['work'], row['exit_code'], row['required_rejection']) == (case, name, 1, expected)
        assert read(stage / 'controller.py') == read(F / 'inputs/evaluation_input_control.py')
        assert load(work / 'subject.json')['case'] == case
        if case in ['weak-root', 'axiom-root']:
            assert load(work / 'Core038.EvaluationInputs.command.json')['exit_code'] == 0
            assert load(work / 'Audit.command.json')['exit_code'] == 1
            assert expected in read(work / 'Audit.stdout.txt').decode()
            assert load(work / 'roots.json') == roots
        else:
            module = TARGET_MODULES.get(case, 'Core038.EvaluationInputs')
            assert load(work / (module + '.command.json'))['exit_code'] == 1
            source = read(work / 'project' / (module.replace('.', '/') + '.lean')).decode().splitlines()
            start = next(i + 1 for i, line in enumerate(source) if line.startswith('theorem ' + expected + ' '))
            end = next((i + 1 for i, line in enumerate(source) if i + 1 > start and line.startswith('theorem ')), len(source) + 1)
            output = read(work / (module + '.stdout.txt')).decode()
            errors = [int(value) for value in re.findall(r'\.lean:(\d+):\d+: error(?:\([^)]*\))?:', output)]
            assert any(start <= line < end for line in errors)
            assert any(phrase in output for phrase in ['unsolved goals', 'Type mismatch', 'type mismatch', 'Tactic `rfl` failed', 'Tactic `decide` proved that the proposition'])
        if case == 'omit-current':
            assert row['safe_but_wrong_current_field_rejected'] is True
        controls.append(dict(run=run, **row))
    development = []
    for i in range(1, 6):
        work = P / 'evaluation-input-development' / f'input062{i:03d}'
        source = read(work / 'project/Core038/EvaluationInputs.lean')
        assert sha(source) == load(work / 'subject.json')['source_sha256']
        development.append(dict(work=f'input062{i:03d}', exit_code=load(work / 'command.json')['exit_code'], source_sha256=sha(source)))
    assert read(P / 'evaluation-input-development/input062005/project/Core038/EvaluationInputs.lean') == read(F / 'model/Core038/EvaluationInputs.lean')
    failures = []
    for run in ['evaluation-input-proof001', 'evaluation-input-proof002']:
        raw, afterRaw = read(F / 'evidence' / run / 'receipt.json'), read(F / 'evidence' / (run + '-source-after.json'))
        receipt, after = json.loads(raw), json.loads(afterRaw)
        assert receipt['exit_code'] == -9 and receipt['stop_reason'] == 'CacheGrowthLimit'
        assert receipt['tree_empty'] and receipt['group_empty'] and not receipt['leftovers_killed'] and after['source_unchanged']
        failures.append(dict(run=run, exit_code=-9, stop_reason='CacheGrowthLimit', acceptance=False,
            receipt_sha256=sha(raw), source_after_sha256=sha(afterRaw)))
    frame = load(F / 'evidence/allocation-phase37-source001.json')
    assert sha(frame['before'].encode()) == frame['before_sha256']
    assert sha(frame['after'].encode()) == frame['after_sha256']
    changed = frame['before']
    for patch in frame['patches']:
        assert changed.count(patch['before']) == 1
        changed = changed.replace(patch['before'], patch['after'], 1)
    assert changed == frame['after'] == read(F / 'inputs/run.py').decode()
    assert 'UnknownAllocationPhase' in read(F / 'evidence/allocation-phase37-red001/stderr.txt').decode()
    assert 'Ran 6 tests' in read(F / 'evidence/allocation-phase37-green001/stderr.txt').decode()
    quality = load(F / 'evidence/current-native-quality-017.json')
    for app in quality['compiled_applications']:
        assert executable_digest(Path(app['path'])) == app['sha256']
    return dict(format='core038.evaluation-input-result.v1', proofs=proofs, closed_runs=closed,
        universal_expected_roots=12, closed_nondegeneracy_and_refusal_roots=11,
        semantic_controls=controls[:4], audit_controls=controls[4:], development=development,
        retained_failures=failures,
        scope='Independent input preservation: matched derived arguments construct a type-consistent body environment; typed entity field erasure/read preserves the declared field value; candidate binding replaces the current row while retaining outer parameters. Candidate extraction carries row/type identity. Actual independent normal-mode literal/parameter/field evaluation returns represented values from input/typing premises, never an assumed desired evaluator result. Original/benign23-root subjects pass selected-root transitive-dependency kernel replay; four semantic and two audit controls reject, including a type-valid stale-row wrong result. StateModels expresses row type consistency, not complete Safety or history validity. Generic operators/derived bodies/query evaluation/folds, full native admission/refinement/memory/compiler/library/cfg and P1-P8/Safety, original observations,50/100ms performance/lifecycle and independent release remain open.',
        native_runtime_source_changed=False, whole_product_complete=False)


if __name__ == '__main__':
    mode = sys.argv[1]
    assert mode in ['write', 'check']
    result = derive()
    path = guarded(F / 'evidence/evaluation-input-001.json')
    if mode == 'write':
        assert not path.exists()
        path.write_text(json.dumps(result, indent=2) + '\n')
    else:
        assert load(path) == result
    print(json.dumps(dict(roots=23, fresh_subjects=2, selected_declarations=4627,
        semantic_controls=4, audit_controls=2, whole_product_complete=False)))
