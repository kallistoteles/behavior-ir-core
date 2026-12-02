"""Derive the bounded evaluation/admission result from closed actual runs."""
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


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(read(guarded(path)))


def closed(run, code, stop=None, allow_killed=False):
    path = F / 'evidence' / run / 'receipt.json'
    receipt = load(path)
    after_path = F / 'evidence' / (run + '-source-after.json')
    after = load(after_path)
    assert receipt['exit_code'] == code and receipt['stop_reason'] == stop, run
    assert receipt['tree_empty'] and receipt['group_empty'] and after['source_unchanged'], run
    assert allow_killed or not receipt['leftovers_killed'], run
    for channel in ['stdout', 'stderr']:
        assert sha(read(path.parent / (channel + '.txt'))) == receipt[channel + '_sha256'], run
    return dict(run=run, exit_code=code, stop_reason=stop,
                leftovers_killed=receipt['leftovers_killed'], wall_ns=receipt['wall_ns'],
                receipt_sha256=sha(read(path)), source_after_sha256=sha(read(after_path)))


def main():
    roots = load(F / 'inputs/evaluation-typing-roots.json')
    proofs = []
    for run, case in [('evaluation-typing-proof002', 'eval052proof002'),
                      ('evaluation-typing-benign001', 'eval052benign001')]:
        row = closed(run, 0)
        work = P / 'evaluation-typing-checks' / case
        result = load(work / 'check/result.json')
        assert result['status'] == 'proved_for_declared_subject'
        assert result['expected_roots'] == roots and len(result['audit']) == 6
        assert result['kernel_scope'] == 'selected_expected_root_transitive_dependencies'
        assert result['all_imported_constants_rechecked'] is False
        assert result['literal_replay_control']['rejection_exit_code'] == 1
        for module, digest in result['source_sha256'].items():
            copied = read(work / 'project' / (module.replace('.', '/') + '.lean'))
            assert sha(copied) == digest
            current = read(F / 'model' / (module.replace('.', '/') + '.lean'))
            if case == 'eval052benign001' and module == 'Core038.EvaluationTyping':
                current += b'\n-- Benign changed source; recheck every expected root.\n'
            assert copied == current
        row.update(roots=len(roots), declarations=result['export_policy']['declaration_count'],
                   result_sha256=sha(read(work / 'check/result.json')))
        proofs.append(row)
    controls = []
    for run, case, message in [
        ('evaluation-typing-wrong-root001', 'eval052wrongroot001', 'Wrong expected theorem type'),
        ('evaluation-typing-axiom002', 'eval052axiom002',
         'Unexpected transitive axiom in Core038.EvaluationTyping.typing_alone_not_type_safety: [Core038.EvaluationTyping.injectedTyping]')]:
        row = closed(run, 1)
        text = read(P / 'evaluation-typing-checks' / case / 'check/lean-Audit/stdout.txt').decode()
        assert message in text
        row.update(rejection=message)
        controls.append(row)
    for run, case, theorem in [
        ('evaluation-typing-wrong-shape001', 'eval052wrongshape001', 'nominal_shape_exact'),
        ('evaluation-typing-wrong-evaluation001', 'eval052wrongeval001', 'malformed_wrap_evaluates')]:
        row = closed(run, 1)
        work = P / 'evaluation-typing-checks' / case
        text = read(work / 'Core038.EvaluationTyping.stdout.txt').decode()
        lines = read(work / 'project/Core038/EvaluationTyping.lean').decode().splitlines()
        start = next(i + 1 for i, line in enumerate(lines) if line.startswith('theorem ' + theorem + ' '))
        end = next((i + 1 for i, line in enumerate(lines) if i + 1 > start and line.startswith('theorem ')), len(lines) + 1)
        errors = [int(x) for x in re.findall(r'\.lean:(\d+):\d+: error: unsolved goals', text)]
        assert any(start <= line < end for line in errors), run
        row.update(rejection='unsolved semantic theorem', theorem=theorem,
                   additional_linter_errors='unused' in text)
        controls.append(row)
    matrix = load(P / 'admission-shape-checks/eval052matrix001/result.json')
    native = closed('admission-shape-matrix001', 0)
    assert (matrix['cases'], matrix['accepted'], matrix['rejected']) == (2560, 410, 2150)
    assert matrix['exact_rejection_diagnostics'] is True and len(matrix['rows']) == 2560
    native.update(cases=matrix['cases'], accepted=matrix['accepted'], rejected=matrix['rejected'],
                  result_sha256=sha(read(P / 'admission-shape-checks/eval052matrix001/result.json')))
    failures = [closed('evaluation-typing-smoke001', 1),
                closed('evaluation-typing-proof001', -9, 'CacheGrowthLimit', True),
                closed('evaluation-typing-axiom001', -9, 'CacheGrowthLimit', True)]
    result = dict(format='core038.evaluation-typing-result.v1', proofs=proofs, controls=controls,
                  native_matrix=native, retained_failures=failures,
                  elaboration_only=closed('evaluation-typing-smoke002', 0),
                  roots=roots, model_sha256=sha(read(F / 'model/Core038/EvaluationTyping.lean')),
                  controller_sha256=sha(read(Path(__file__))),
                  scope='Six independent model roots establish necessary nominal shape conditions and an unadmitted-descriptor counterexample to typing-only evaluation type safety. Native admission already rejects that descriptor. The finite CLI matrix checks shape acceptance and exact rejection diagnostics; accepted declaration/program hash derivation, general Rust/Lean correspondence, full admission/context/type safety, T007 and P1-P8/Safety remain open.',
                  native_correspondence='unestablished', whole_product_complete=False)
    target = guarded(F / 'evidence/evaluation-typing-001.json')
    if sys.argv[1:] == ['write']:
        assert not target.exists()
        target.write_text(json.dumps(result, indent=2) + '\n')
    else:
        assert sys.argv[1:] == ['check'] and load(target) == result
    print(json.dumps(dict(roots=len(roots), controls=len(controls), native_cases=matrix['cases'],
                          whole_product_complete=False)))


if __name__ == '__main__':
    main()
