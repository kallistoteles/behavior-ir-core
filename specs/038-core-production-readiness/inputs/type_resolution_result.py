"""Derive scoped type-resolution evidence from closed source-bound runs."""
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
    roots = load(F / 'inputs/type-resolution-roots.json')
    proofs = []
    for run, case in [('type-resolution-proof001', 'eval053proof001'),
                      ('type-resolution-benign001', 'eval053benign001')]:
        row = closed(run, 0)
        work = P / 'type-resolution-checks' / case
        result = load(work / 'check/result.json')
        assert result['status'] == 'proved_for_declared_subject'
        assert result['expected_roots'] == roots and len(result['audit']) == 10
        assert result['kernel_scope'] == 'selected_expected_root_transitive_dependencies'
        assert result['all_imported_constants_rechecked'] is False
        assert result['literal_replay_control']['rejection_exit_code'] == 1
        assert read(work / 'plan.json') == read(F / 'inputs/type-resolution-001.json')
        for module, digest in result['source_sha256'].items():
            copied = read(work / 'project' / (module.replace('.', '/') + '.lean'))
            assert sha(copied) == digest
            current = read(F / 'model' / (module.replace('.', '/') + '.lean'))
            if case == 'eval053benign001' and module == 'Core038.TypeResolution':
                current += b'\n-- Benign changed resolution source; independently recheck all roots.\n'
            assert copied == current
        row.update(roots=len(roots), declarations=result['export_policy']['declaration_count'],
                   result_sha256=sha(read(work / 'check/result.json')))
        proofs.append(row)
    controls = []
    for run, case, theorem in [
        ('type-resolution-wrong-reference001', 'eval053wrongref001', 'resolution_sound'),
        ('type-resolution-lost-metadata001', 'eval053metadata001', 'nominal_metadata'),
        ('type-resolution-wrong-exact001', 'eval053wrongexact001', 'exact_rejects_nondecimal'),
        ('type-resolution-outer-error001', 'eval053outererror001', 'nested_unknown_first')]:
        row = closed(run, 1)
        work = P / 'type-resolution-checks' / case
        text = read(work / 'Core038.TypeResolution.stdout.txt').decode()
        lines = read(work / 'project/Core038/TypeResolution.lean').decode().splitlines()
        start = next(i + 1 for i, line in enumerate(lines) if line.startswith('theorem ' + theorem + ' '))
        end = next((i + 1 for i, line in enumerate(lines) if i + 1 > start and line.startswith('theorem ')), len(lines) + 1)
        errors = [int(x) for x in re.findall(r'\.lean:(\d+):\d+: error: unsolved goals', text)]
        assert any(start <= line < end for line in errors), run
        row.update(rejection='unsolved semantic theorem', theorem=theorem,
                   additional_linter_errors='unused' in text)
        controls.append(row)
    for run, case, message in [
        ('type-resolution-weak-root001', 'eval053weakroot001', 'Wrong expected theorem type'),
        ('type-resolution-axiom001', 'eval053axiom001',
         'Unexpected transitive axiom in Core038.TypeResolution.nested_unknown_first: [Core038.TypeResolution.injectedResolution]')]:
        row = closed(run, 1)
        text = read(P / 'type-resolution-checks' / case / 'Audit.stdout.txt').decode()
        assert message in text
        row['rejection'] = message
        controls.append(row)
    native = closed('type-resolution-native001', 0)
    matrix = load(P / 'type-resolution-native/eval053native001/result.json')
    assert (matrix['cases'], matrix['accepted'], matrix['rejected']) == (460, 113, 347)
    counts = dict(collections.Counter(x['stage'] for x in matrix['rows']))
    assert counts == {'accepted': 113, 'resolution': 314, 'field-after-resolution': 25,
                      'wire-version-before-resolution': 8}
    assert len(matrix['id_reference_distinction']) == 8
    for pair in matrix['id_reference_distinction']:
        assert pair['identity'][0] != pair['reference'][0]
        assert pair['identity'][1] != pair['reference'][1]
    native.update(cases=460, stages=counts, id_reference_distinctions=8,
                  result_sha256=sha(read(P / 'type-resolution-native/eval053native001/result.json')))
    result = dict(format='core038.type-resolution-result.v1', proofs=proofs, controls=controls,
                  native_matrix=native, roots=roots,
                  retained_failures=[closed('type-resolution-smoke001', 1)],
                  elaboration_only=closed('type-resolution-smoke002', 0),
                  model_sha256=sha(read(F / 'model/Core038/TypeResolution.lean')),
                  controller_sha256=sha(read(Path(__file__))),
                  scope='Ten universal independent type-resolution laws against a supplied registry, with explicit necessary descriptor/name-binding premises. Exact native rejection/first-error comparisons are finite; wire/profile/use-site restrictions, declaration construction/hash derivation, complete admitted context/evaluation, Rust correspondence, T007 and P1-P8/Safety remain open. Id/Ref semantic type equality does not erase original reference metadata or program identity.',
                  native_correspondence='unestablished', whole_product_complete=False)
    target = guarded(F / 'evidence/type-resolution-001.json')
    if sys.argv[1:] == ['write']:
        assert not target.exists()
        target.write_text(json.dumps(result, indent=2) + '\n')
    else:
        assert sys.argv[1:] == ['check'] and load(target) == result
    print(json.dumps(dict(roots=len(roots), controls=len(controls), native_cases=460,
                          whole_product_complete=False)))


if __name__ == '__main__':
    main()
