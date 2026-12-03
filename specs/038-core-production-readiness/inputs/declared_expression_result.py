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
from declared_expression_control import CASES
from endpoint_baseline import executable_digest

CONTROL_RUNS = ['declared-expression-control-omit-list002', 'declared-expression-control-omit-query001', 'declared-expression-control-omit-formal001', 'declared-expression-control-name-only001', 'declared-expression-control-weak-root001', 'declared-expression-control-axiom-root001']
RUNS = {
    **{f'declared-expression-development{i:03d}': 0 if i in [3, 7] else 1 for i in range(1, 8)},
    'declared-expression-proof001': 0, 'declared-expression-benign001': 0,
    'declared-expression-control-omit-list001': 1,
    **{run: 0 for run in CONTROL_RUNS},
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(read(guarded(path)))


def derive():
    closed = [closure(run, code) for run, code in RUNS.items()]
    roots = load(F / 'inputs/declared-expression-roots.json')
    assert len(roots) == 22
    proofs = []
    for run, name, benign in [('declared-expression-proof001', 'decl061proof001', False),
                              ('declared-expression-benign001', 'decl061benign001', True)]:
        work = P / 'registry-construction-checks' / name
        result, subject = load(work / 'check/result.json'), load(work / 'subject.json')
        assert result['status'] == 'proved_for_declared_subject' and result['expected_roots'] == roots
        assert len(result['audit']) == 22 and result['export_policy']['declaration_count'] == 3767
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
            if benign and row['module'] == 'Core038.DeclaredExpressions':
                expected += b'\n-- Benign expression proof-source change; all independent expected roots are unchanged.\n'
            assert raw == expected and (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
            assert result['source_sha256'][row['module']] == row['sha256']
        proofs.append(dict(run=run, work=name, roots=22, selected_declarations=3767,
            result_sha256=sha(read(work / 'check/result.json')), invalid_proof_rejected=True))
    controls = []
    for run, (case, (name, expected)) in zip(CONTROL_RUNS, CASES.items(), strict=True):
        stage, work = P / 'declared-expression-controls' / name, P / 'registry-construction-checks' / name
        row = load(stage / 'result.json')
        assert row['complete'] and (row['case'], row['work'], row['exit_code'], row['required_rejection']) == (case, name, 1, expected)
        assert read(stage / 'controller.py') == read(F / 'inputs/declared_expression_control.py')
        assert load(work / 'subject.json')['case'] == case
        if case in ['weak-root', 'axiom-root']:
            assert load(work / 'Core038.DeclaredExpressions.command.json')['exit_code'] == 0
            assert load(work / 'Audit.command.json')['exit_code'] == 1
            assert expected in read(work / 'Audit.stdout.txt').decode()
            assert load(work / 'roots.json') == roots
        else:
            assert load(work / 'Core038.DeclaredExpressions.command.json')['exit_code'] == 1
            source = read(work / 'project/Core038/DeclaredExpressions.lean').decode().splitlines()
            start = next(i + 1 for i, line in enumerate(source) if line.startswith('theorem ' + expected + ' '))
            end = next((i + 1 for i, line in enumerate(source) if i + 1 > start and line.startswith('theorem ')), len(source) + 1)
            output = read(work / 'Core038.DeclaredExpressions.stdout.txt').decode()
            errors = [int(value) for value in re.findall(r'\.lean:(\d+):\d+: error(?:\([^)]*\))?:', output)]
            assert any(start <= line < end for line in errors)
            assert any(phrase in output for phrase in ['unsolved goals', 'Type mismatch', 'type mismatch', 'Tactic `rfl` failed', 'Tactic `decide` proved that the proposition'])
        controls.append(dict(run=run, **row))
    development = []
    for i in range(1, 8):
        work = P / 'declared-expression-development' / f'decl061{i:03d}'
        source = read(work / 'project/Core038/DeclaredExpressions.lean')
        assert sha(source) == load(work / 'subject.json')['source_sha256']
        development.append(dict(work=f'decl061{i:03d}', exit_code=load(work / 'command.json')['exit_code'], source_sha256=sha(source)))
    assert read(P / 'declared-expression-development/decl061007/project/Core038/DeclaredExpressions.lean') == read(F / 'model/Core038/DeclaredExpressions.lean')
    failed = P / 'declared-expression-controls/decl061list001'
    assert load(failed / 'command.json')['exit_code'] == 1
    assert 'StopIteration' in read(F / 'evidence/declared-expression-control-omit-list001/stderr.txt').decode()
    failures = [dict(run='declared-expression-control-omit-list001', acceptance=False,
        explanation='The mutated collector failed the structural theorem, but the control harness read AdmittedSchema instead of DeclaredExpressions when locating the theorem range. This attempt is not accepted. The fixed path and fresh list002 subject supply the accepted control.',
        controller_sha256=sha(read(failed / 'controller.py')))]
    quality = load(F / 'evidence/current-native-quality-017.json')
    for app in quality['compiled_applications']:
        assert executable_digest(Path(app['path'])) == app['sha256']
    return dict(format='core038.declared-expression-result.v1', proofs=proofs, closed_runs=closed,
        universal_expected_roots=11, closed_nondegeneracy_and_refusal_roots=11,
        semantic_controls=controls[:4], audit_controls=controls[4:], development=development,
        retained_failures=failures,
        scope='Independent declaration metadata checking for every normalized expression/query annotation, derived formal and nested body. Independent syntax containment proves child and transitive descendant coverage; final constructed registry soundness supplies exact declared-type reflection. Original/benign22-root subjects pass selected-root transitive-dependency kernel replay; four semantic and two audit controls reject. Eleven concrete metadata traversal/refusal checks include forged descriptors with unchanged names/digests. Operator typing, literal payload validity, generic evaluation safety, native admission/refinement/memory/compiler/library/cfg and P1-P8/Safety, original observations,50/100ms performance/lifecycle and independent release remain open.',
        native_runtime_source_changed=False, whole_product_complete=False)


if __name__ == '__main__':
    mode = sys.argv[1]
    assert mode in ['write', 'check']
    result = derive()
    path = guarded(F / 'evidence/declared-expression-001.json')
    if mode == 'write':
        assert not path.exists()
        path.write_text(json.dumps(result, indent=2) + '\n')
    else:
        assert load(path) == result
    print(json.dumps(dict(roots=22, fresh_subjects=2, selected_declarations=3767,
        semantic_controls=4, audit_controls=2, whole_product_complete=False)))
