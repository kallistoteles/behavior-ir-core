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
from query_evaluation_control import CASES as ORIGINAL_CASES, TARGET_MODULES, EXACT_FAILURES
from query_evaluation_cache_validation import validate as validate_cache
from replay_tool_cache import check as check_cached_tool

CASES = dict(ORIGINAL_CASES)
CASES["weak-root"] = ("query063weak002", ORIGINAL_CASES["weak-root"][1])
from endpoint_baseline import executable_digest

CONTROL_RUNS = ['query-evaluation-control-' + case + ('002' if case == 'weak-root' else '001') for case in CASES]
RUNS = {
    **{f'query-evaluation-development{i:03d}': 0 if i in [4, 7] else 1 for i in range(1, 8)},
    'query-evaluation-proof002': 0, 'query-evaluation-benign001': 0,
    'replay-tool-cache-controls001': 1, 'replay-tool-cache-controls002': 0, 'replay-tool-cache-controls003': 0,
    **{run: 0 for run in CONTROL_RUNS},
}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(read(guarded(path)))


def derive():
    closed = [closure(run, code) for run, code in RUNS.items()]
    cache = validate_cache()
    plan = load(F / "inputs/query-evaluation-plan-001.json")
    roots = load(F / 'inputs/query-evaluation-roots.json')
    assert len(roots) == 23
    proofs = []
    for run, name, benign in [('query-evaluation-proof002', 'query063proof002', False),
                              ('query-evaluation-benign001', 'query063benign001', True)]:
        work = P / 'registry-construction-checks' / name
        result, subject = load(work / 'check/result.json'), load(work / 'subject.json')
        assert result['status'] == 'proved_for_declared_subject' and result['expected_roots'] == roots
        assert len(result['audit']) == 23 and result['export_policy']['declaration_count'] == 6285
        assert result['all_imported_constants_rechecked'] is False
        assert set(result['export_policy']['axioms']) <= {'Classical.choice', 'Quot.sound', 'propext'}
        assert result['literal_replay_control']['rejection_exit_code'] == 1
        assert all(row['exit_code'] == (1 if row['label'] == 'fresh-kernel-wrong-proof' else 0)
                   for row in result['commands'])
        assert any(row['label'] == 'fresh-kernel' for row in result['commands'])
        expected_labels = ['compile-kernel-replay', 'reuse-kernel-replay',
            *['lean-' + module.replace('.', '-') for module in plan['model_modules']],
            'lean-Audit', 'export-roots', 'fresh-kernel', 'fresh-kernel-wrong-proof']
        assert [row['label'] for row in result['commands']] == expected_labels
        literal = result['literal_replay_control']
        meta = check_cached_tool(F / 'inputs/replay-tool-cache-001.json', work / 'project/KernelLiteralReplay.lean',
                                 work / 'project/KernelLiteralReplay.c', work / 'compiled/kernel-literal-replay')
        assert executable_digest(work / 'compiled/kernel-literal-replay') == cache['base_tool']['executable_sha256']
        assert literal['source_sha256'] == meta['source_sha256'] and literal['c_source_sha256'] == meta['c_source_sha256']
        assert literal['executable_sha256'] == meta['executable_sha256'] and literal['compiler'] == meta['compiler']
        assert literal['tool_cache'] == dict(policy_sha256=meta['policy_sha256'], helper_sha256=meta['helper_sha256'], evidence=meta)
        assert read(work / 'controller.py') == read(F / 'inputs/query_evaluation_gate.py')
        for filename in ['proof_check_cached_tool.py', 'replay_tool_cache.py', 'replay-tool-cache-001.json']:
            assert read(work / 'tooling' / filename) == read(F / 'inputs' / filename)
        assert read(work / 'tooling/original_check_proofs.py') == read(R / 'experiments/transition-study036/check_proofs.py')
        assert read(work / 'tooling/source-frame.json') == read(F / 'evidence/replay-tool-cache-source063001.json')
        assert sha(complete_export(work / 'check/export-roots/stdout.txt')) == result['export_sha256']
        assert sha(complete_export(work / 'check/wrong-root-proof.jsonl')) == result['literal_replay_control']['wrong_proof_sha256']
        assert sha(read(work / 'project/KernelLiteralReplay.lean')) == result['literal_replay_control']['source_sha256']
        assert sha(read(work / 'project/KernelLiteralReplay.c')) == result['literal_replay_control']['c_source_sha256']
        for row in subject['sources']:
            relative = row['module'].replace('.', '/') + '.lean'
            raw, expected = read(work / 'project' / relative), read(F / 'model' / relative)
            if benign and row['module'] == 'Core038.QueryEvaluation':
                expected += b'\n-- Benign query proof-source change; all independent expected roots are unchanged.\n'
            assert raw == expected and (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
            assert result['source_sha256'][row['module']] == row['sha256']
        proofs.append(dict(run=run, work=name, roots=23, selected_declarations=6285,
            result_sha256=sha(read(work / 'check/result.json')), invalid_proof_rejected=True))
    controls = []
    for run, (case, (name, expected)) in zip(CONTROL_RUNS, CASES.items(), strict=True):
        stage, work = P / 'query-evaluation-controls' / name, P / 'registry-construction-checks' / name
        row = load(stage / 'result.json')
        assert row['complete'] and (row['case'], row['work'], row['exit_code'], row['required_rejection']) == (case, name, 1, expected)
        assert read(stage / 'controller.py') == read(F / 'inputs' / ('query_evaluation_control_retry.py' if case == 'weak-root' else 'query_evaluation_control.py'))
        assert load(work / 'subject.json')['case'] == case
        if case in ['weak-root', 'axiom-root']:
            assert load(work / 'Core038.QueryEvaluation.command.json')['exit_code'] == 0
            assert load(work / 'Audit.command.json')['exit_code'] == 1
            assert expected in read(work / 'Audit.stdout.txt').decode()
            assert load(work / 'roots.json') == roots
        else:
            module = TARGET_MODULES.get(case, 'Core038.QueryEvaluation')
            assert load(work / (module + '.command.json'))['exit_code'] == 1
            source = read(work / 'project' / (module.replace('.', '/') + '.lean')).decode().splitlines()
            start = next(i + 1 for i, line in enumerate(source) if line.startswith('theorem ' + expected + ' '))
            end = next((i + 1 for i, line in enumerate(source) if i + 1 > start and line.startswith('theorem ')), len(source) + 1)
            output = read(work / (module + '.stdout.txt')).decode()
            errors = [int(value) for value in re.findall(r'\.lean:(\d+):\d+: error(?:\([^)]*\))?:', output)]
            assert any(start <= line < end for line in errors)
            assert any(phrase in output for phrase in ['unsolved goals', 'Type mismatch', 'type mismatch', 'Tactic `rfl` failed', 'Tactic `decide` proved that the proposition'])
        if case in EXACT_FAILURES:
            assert row['exact_semantic_countercase_rejected'] == EXACT_FAILURES[case]
            exactStart = next(i + 1 for i, line in enumerate(source) if line.startswith('theorem ' + EXACT_FAILURES[case] + ' '))
            exactEnd = next((i + 1 for i, line in enumerate(source) if i + 1 > exactStart and line.startswith('theorem ')), len(source) + 1)
            assert any(exactStart <= line < exactEnd for line in errors)
        controls.append(dict(run=run, **row))
    development = []
    for i in range(1, 8):
        work = P / 'query-evaluation-development' / f'query063{i:03d}'
        source = read(work / 'project/Core038/QueryEvaluation.lean')
        assert sha(source) == load(work / 'subject.json')['source_sha256']
        development.append(dict(work=f'query063{i:03d}', exit_code=load(work / 'command.json')['exit_code'], source_sha256=sha(source)))
    assert read(P / 'query-evaluation-development/query063007/project/Core038/QueryEvaluation.lean') == read(F / 'model/Core038/QueryEvaluation.lean')
    failures = []
    for run in ['query-evaluation-proof001', 'query-evaluation-control-weak-root001']:
        raw, afterRaw = read(F / 'evidence' / run / 'receipt.json'), read(F / 'evidence' / (run + '-source-after.json'))
        receipt, after = json.loads(raw), json.loads(afterRaw)
        assert receipt['exit_code'] == -9 and receipt['stop_reason'] == 'CacheGrowthLimit'
        assert receipt['tree_empty'] and receipt['group_empty'] and not receipt['leftovers_killed'] and after['source_unchanged']
        failures.append(dict(run=run, exit_code=-9, stop_reason='CacheGrowthLimit', acceptance=False,
            receipt_sha256=sha(raw), source_after_sha256=sha(afterRaw)))
    retry = load(F / 'evidence/query-evaluation-control-retry063001.json')
    original, updated = read(F / retry['original']), read(F / retry['retry'])
    assert sha(original) == retry['before_sha256'] and sha(updated) == retry['after_sha256']
    assert original.count(retry['before'].encode()) == 1 and original.replace(retry['before'].encode(), retry['after'].encode(), 1) == updated
    quality = load(F / 'evidence/current-native-quality-017.json')
    for app in quality['compiled_applications']:
        assert executable_digest(Path(app['path'])) == app['sha256']
    return dict(format='core038.query-evaluation-result.v1', proofs=proofs, closed_runs=closed,
        universal_expected_roots=14, closed_nondegeneracy_and_refusal_roots=9,
        semantic_controls=controls[:7], audit_controls=controls[7:], development=development,
        retained_failures=failures, checker_tool_cache=cache,
        scope='Independent exact effectful query semantics over all three relational/source IR query forms: positive/negative membership, eager set operands, exact errors/events and first-error prefixes; source compilation includes legacy phase policy. Successful rows form an ordered sublist preserving input multiplicity and inherit row typing/selected-body environment premises. Actual independent count success preserves integer bounds; Boolean folds have exact full evaluation equations, result typing and inhabited typed examples. Original/benign23-root subjects pass selected-root transitive-dependency kernel replay over6285 declarations. Seven semantic and two audit controls reject, including type-valid wrong counts/Boolean results and wrong phases. A byte-identical checked compiler artifact is reused; every application module, audit, export, fresh default kernel process and invalid proof remain fresh. No earlier application proof acceptance is inherited. Predicate expression correctness, complete candidate acquisition/state/Safety/history validity, generic numeric/derived/extreme/sum evaluation, native Rust P1-P8/Safety, original observations,50/100ms performance/lifecycle and independent release remain open.',
        native_runtime_source_changed=False, whole_product_complete=False)


if __name__ == '__main__':
    mode = sys.argv[1]
    assert mode in ['write', 'check']
    result = derive()
    path = guarded(F / 'evidence/query-evaluation-001.json')
    if mode == 'write':
        assert not path.exists()
        path.write_text(json.dumps(result, indent=2) + '\n')
    else:
        assert load(path) == result
    print(json.dumps(dict(roots=23, fresh_subjects=2, selected_declarations=6285,
        semantic_controls=7, audit_controls=2, whole_product_complete=False)))
