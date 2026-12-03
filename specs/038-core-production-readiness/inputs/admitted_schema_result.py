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
from admitted_schema_control import CASES
from endpoint_baseline import executable_digest

CONTROL_RUNS = ['admitted-schema-control-' + name + '001'
                for name in ['empty', 'predeclared', 'name', 'field', 'weak', 'axiom']]
RUNS = {
    'allocation-phase36-red001': 1, 'allocation-phase36-green001': 0,
    **{f'admitted-schema-development{i:03d}': 0 if i in [5, 8, 9] else 1 for i in range(1, 10)},
    'admitted-schema-proof001': 1, 'admitted-schema-audit-diagnostic001': 1,
    'admitted-schema-type-diagnostic001': 1, 'admitted-schema-type-diagnostic002': 0,
    'admitted-schema-proof003': 0, 'admitted-schema-benign002': 0,
    **{run: 0 for run in CONTROL_RUNS},
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(read(guarded(path)))


def derive():
    closed = [closure(run, code) for run, code in RUNS.items()]
    roots = load(F / 'inputs/admitted-schema-roots.json')
    assert len(roots) == 21
    proofs = []
    for run, name, benign in [('admitted-schema-proof003', 'schema060proof003', False),
                              ('admitted-schema-benign002', 'schema060benign002', True)]:
        work = P / 'registry-construction-checks' / name
        result, subject = load(work / 'check/result.json'), load(work / 'subject.json')
        assert result['status'] == 'proved_for_declared_subject' and result['expected_roots'] == roots
        assert len(result['audit']) == 21 and result['export_policy']['declaration_count'] == 5115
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
            if benign and row['module'] == 'Core038.AdmittedSchema':
                expected += b'\n-- Benign schema proof-source change; all independent expected roots are unchanged.\n'
            assert raw == expected and (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
            assert result['source_sha256'][row['module']] == row['sha256']
        proofs.append(dict(run=run, work=name, roots=21, selected_declarations=5115,
            result_sha256=sha(read(work / 'check/result.json')), invalid_proof_rejected=True))
    controls = []
    for run, (case, (name, expected)) in zip(CONTROL_RUNS, CASES.items(), strict=True):
        stage, work = P / 'schema-context-controls' / name, P / 'registry-construction-checks' / name
        row = load(stage / 'result.json')
        assert row['complete'] and (row['case'], row['work'], row['exit_code'], row['required_rejection']) == (case, name, 1, expected)
        assert read(stage / 'controller.py') == read(F / 'inputs/admitted_schema_control.py')
        assert load(work / 'subject.json')['case'] == case
        if case in ['weak-root', 'axiom-root']:
            assert load(work / 'Core038.AdmittedSchema.command.json')['exit_code'] == 0
            assert load(work / 'Audit.command.json')['exit_code'] == 1
            assert expected in read(work / 'Audit.stdout.txt').decode()
            assert load(work / 'roots.json') == roots
        else:
            assert load(work / 'Core038.AdmittedSchema.command.json')['exit_code'] == 1
            source = read(work / 'project/Core038/AdmittedSchema.lean').decode().splitlines()
            start = next(i + 1 for i, line in enumerate(source) if line.startswith('theorem ' + expected + ' '))
            end = next((i + 1 for i, line in enumerate(source) if i + 1 > start and line.startswith('theorem ')), len(source) + 1)
            output = read(work / 'Core038.AdmittedSchema.stdout.txt').decode()
            errors = [int(value) for value in re.findall(r'\.lean:(\d+):\d+: error(?:\([^)]*\))?:', output)]
            assert any(start <= line < end for line in errors)
            assert any(phrase in output for phrase in ['unsolved goals', 'Type mismatch', 'type mismatch', 'Tactic `rfl` failed', 'Tactic `decide` proved that the proposition'])
        controls.append(dict(run=run, **row))
    development = []
    for i in range(1, 10):
        work = P / 'schema-context-development' / f'schema060{i:03d}'
        source = read(work / 'project/Core038/AdmittedSchema.lean')
        assert sha(source) == load(work / 'subject.json')['source_sha256']
        development.append(dict(work=f'schema060{i:03d}', exit_code=load(work / 'command.json')['exit_code'], source_sha256=sha(source)))
    assert read(P / 'schema-context-development/schema060009/project/Core038/AdmittedSchema.lean') == read(F / 'model/Core038/AdmittedSchema.lean')
    failures = []
    for run, code, stop in [('admitted-schema-proof002', -9, 'CacheGrowthLimit'),
                            ('admitted-schema-benign001', None, 'SpawnError')]:
        receipt_raw, after_raw = read(F / 'evidence' / run / 'receipt.json'), read(F / 'evidence' / (run + '-source-after.json'))
        receipt, after = json.loads(receipt_raw), json.loads(after_raw)
        assert receipt['exit_code'] == code and receipt['stop_reason'] == stop
        assert receipt['tree_empty'] and receipt['group_empty'] and after['source_unchanged'] and not receipt['leftovers_killed']
        failures.append(dict(run=run, exit_code=code, stop_reason=stop, acceptance=False,
            argv=receipt['argv'], receipt_sha256=sha(receipt_raw), source_after_sha256=sha(after_raw)))
    quality = load(F / 'evidence/current-native-quality-017.json')
    for app in quality['compiled_applications']:
        assert executable_digest(Path(app['path'])) == app['sha256']
    return dict(format='core038.admitted-schema-result.v1', proofs=proofs, closed_runs=closed,
        universal_expected_roots=13, closed_nondegeneracy_and_refusal_roots=8,
        semantic_controls=controls[:4], audit_controls=controls[4:], development=development,
        retained_failures=failures,
        expected_type_diagnostic='AS20 anonymous RawEntity constructor under overloaded append remained a metavariable in the independently expected type. An explicit RawEntity ascription resolves it without changing the claim. Original and corrected contracts and diagnostic output remain.',
        scope='Independent final schema composition: clean information construction supplies complete entity-name coverage, exact final schema binding and declared field types without assuming the desired context coverage. Original/benign21-root subjects pass selected-root transitive-dependency kernel replay; four semantic and two audit controls reject. Eight concrete claims prevent empty-context/empty-schema and refusal vacuity. Complete native constructor/hash/wire/behavior, generic evaluation safety, native memory/compiler/library/cfg and P1-P8/Safety, original observations,50/100ms performance/lifecycle and independent release remain open.',
        native_runtime_source_changed=False, whole_product_complete=False)


if __name__ == '__main__':
    mode = sys.argv[1]
    assert mode in ['write', 'check']
    result = derive()
    path = guarded(F / 'evidence/admitted-schema-001.json')
    if mode == 'write':
        assert not path.exists()
        path.write_text(json.dumps(result, indent=2) + '\n')
    else:
        assert load(path) == result
    print(json.dumps(dict(roots=21, fresh_subjects=2, selected_declarations=5115,
        semantic_controls=4, audit_controls=2, whole_product_complete=False)))
