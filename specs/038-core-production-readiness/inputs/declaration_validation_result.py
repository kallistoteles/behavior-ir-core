"""Derive scoped declaration-validation evidence from closed source-bound runs."""
import collections
import json
from pathlib import Path
import re
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from evaluation_typing_result import closed, load, sha


def main():
    roots = load(F / 'inputs/declaration-validation-roots.json')
    proofs = []
    for run, case in [('declaration-validation-proof001', 'eval054proof001'),
                      ('declaration-validation-benign001', 'eval054benign001')]:
        row = closed(run, 0)
        work = P / 'declaration-validation-checks' / case
        result = load(work / 'check/result.json')
        assert result['status'] == 'proved_for_declared_subject'
        assert result['expected_roots'] == roots and len(result['audit']) == 12
        assert result['kernel_scope'] == 'selected_expected_root_transitive_dependencies'
        assert result['all_imported_constants_rechecked'] is False
        assert result['literal_replay_control']['rejection_exit_code'] == 1
        assert read(work / 'plan.json') == read(F / 'inputs/declaration-validation-001.json')
        for module, digest in result['source_sha256'].items():
            copied = read(work / 'project' / (module.replace('.', '/') + '.lean'))
            assert sha(copied) == digest
            current = read(F / 'model' / (module.replace('.', '/') + '.lean'))
            if case == 'eval054benign001' and module == 'Core038.DeclarationValidation':
                current += b'\n-- Benign changed declaration source; independently recheck all roots.\n'
            assert copied == current
        row.update(roots=len(roots), declarations=result['export_policy']['declaration_count'],
                   result_sha256=sha(read(work / 'check/result.json')))
        proofs.append(row)
    controls = []
    for run, case, theorem in [
        ('declaration-validation-drop-operation001', 'eval054dropop001', 'unknown_operation_retained'),
        ('declaration-validation-scale-type001', 'eval054scaletype001', 'normalized_scale_valid'),
        ('declaration-validation-discard-candidate001', 'eval054discard001', 'invalid_scale_retains_candidate'),
        ('declaration-validation-forget-name001', 'eval054forget001', 'invalid_enum_still_claims'),
        ('declaration-validation-ignore-errors001', 'eval054ignore001', 'errors_prevent_admission')]:
        row = closed(run, 1)
        work = P / 'declaration-validation-checks' / case
        text = read(work / 'Core038.DeclarationValidation.stdout.txt').decode()
        lines = read(work / 'project/Core038/DeclarationValidation.lean').decode().splitlines()
        start = next(i + 1 for i, line in enumerate(lines) if line.startswith('theorem ' + theorem + ' '))
        end = next((i + 1 for i, line in enumerate(lines) if i + 1 > start and line.startswith('theorem ')), len(lines) + 1)
        errors = [int(x) for x in re.findall(r'\.lean:(\d+):\d+: error: unsolved goals', text)]
        assert any(start <= line < end for line in errors), run
        row.update(rejection='unsolved semantic theorem', theorem=theorem,
                   additional_linter_errors='unused' in text)
        controls.append(row)
    for run, case, message in [
        ('declaration-validation-weak-root001', 'eval054weakroot001', 'Wrong expected theorem type'),
        ('declaration-validation-axiom001', 'eval054axiom001',
         'Unexpected transitive axiom in Core038.DeclarationValidation.invalid_scale_retains_candidate: [Core038.DeclarationValidation.injectedValidation]')]:
        row = closed(run, 1)
        text = read(P / 'declaration-validation-checks' / case / 'Audit.stdout.txt').decode()
        assert message in text
        row['rejection'] = message
        controls.append(row)
    native = closed('declaration-validation-native001', 0)
    matrix = load(P / 'declaration-validation-native/eval054native001/result.json')
    assert (matrix['cases'], matrix['accepted'], matrix['rejected']) == (1235, 90, 1145)
    assert len(matrix['rows']) == 1235
    counts = dict(collections.Counter(x['label'] for x in matrix['rows'] if not x['label'].startswith('nominal-')))
    assert len(counts) == 7 and all(value == 5 for value in counts.values())
    native.update(cases=1235, accepted=90, rejected=1145, namespace_cases=counts,
                  result_sha256=sha(read(P / 'declaration-validation-native/eval054native001/result.json')))
    result = dict(format='core038.declaration-validation-result.v1', proofs=proofs, controls=controls,
                  native_matrix=native, roots=roots,
                  retained_failures=[closed('declaration-validation-smoke001', 1)],
                  elaboration_only=closed('declaration-validation-smoke002', 0),
                  model_sha256=sha(read(F / 'model/Core038/DeclarationValidation.lean')),
                  controller_sha256=sha(read(Path(__file__))),
                  scope='Twelve universal independent pre-hash validation laws preserve partial candidates, complete original declaration data, errors and name claims. Concrete digest computation, fields/behavior construction, decoding/full admission, native correspondence, T007 and P1-P8/Safety remain open. Finite CLI cases compare complete rejection diagnostics, including dependent-field effects of partial candidates and failed-name reservation.',
                  native_correspondence='unestablished', whole_product_complete=False)
    target = guarded(F / 'evidence/declaration-validation-001.json')
    if sys.argv[1:] == ['write']:
        assert not target.exists()
        target.write_text(json.dumps(result, indent=2) + '\n')
    else:
        assert sys.argv[1:] == ['check'] and load(target) == result
    print(json.dumps(dict(roots=len(roots), controls=len(controls), native_cases=1235,
                          whole_product_complete=False)))


if __name__ == '__main__':
    main()
