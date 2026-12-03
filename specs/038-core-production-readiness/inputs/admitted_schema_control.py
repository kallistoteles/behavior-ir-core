"""Require rejection at the intended semantic theorem or independent audit."""
import json
from pathlib import Path
import re
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded

CASES = {
    'empty-context': ('schema060empty001', 'declared_type_entity_transfer'),
    'predeclared-context': ('schema060predeclared001', 'final_entity_context'),
    'forget-name': ('schema060name001', 'clean_name_step_covers'),
    'omit-field-type': ('schema060field001', 'field_well_formed'),
    'weak-root': ('schema060weak001', 'Wrong expected theorem type: AS21'),
    'axiom-root': ('schema060axiom001', 'Unexpected transitive axiom'),
}


def load(path):
    return json.loads(read(guarded(path)))


def main():
    case, name = sys.argv[1:3]
    assert len(sys.argv) == 3 and case in CASES and name == CASES[case][0]
    expected = CASES[case][1]
    stage = guarded(P / 'schema-context-controls' / name)
    stage.mkdir(parents=True, mode=0o700, exist_ok=False)
    guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
    mode = 'audit' if case in ['weak-root', 'axiom-root'] else 'smoke'
    argv = [sys.executable, '-B', str(F / 'inputs/admitted_schema_gate.py'), mode, name, case]
    child = subprocess.run(argv, cwd=R, capture_output=True, timeout=600)
    for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
        guarded(stage / (channel + '.txt')).write_bytes(raw)
    row = dict(case=case, work=name, argv=argv, exit_code=child.returncode, required_rejection=expected)
    guarded(stage / 'command.json').write_text(json.dumps(row, indent=2) + '\n')
    assert child.returncode == 1, row
    work = guarded(P / 'registry-construction-checks' / name)
    assert load(work / 'subject.json')['case'] == case
    if mode == 'audit':
        assert load(work / 'Core038.AdmittedSchema.command.json')['exit_code'] == 0
        assert load(work / 'Audit.command.json')['exit_code'] == 1
        assert expected in read(work / 'Audit.stdout.txt').decode(), row
        assert load(work / 'roots.json') == load(F / 'inputs/admitted-schema-roots.json')
        row['rejection'] = 'independent expected-type/axiom audit'
    else:
        assert load(work / 'Core038.AdmittedSchema.command.json')['exit_code'] == 1
        source = read(work / 'project/Core038/AdmittedSchema.lean').decode().splitlines()
        start = next(i + 1 for i, line in enumerate(source) if line.startswith('theorem ' + expected + ' '))
        end = next((i + 1 for i, line in enumerate(source) if i + 1 > start and line.startswith('theorem ')), len(source) + 1)
        output = read(work / 'Core038.AdmittedSchema.stdout.txt').decode()
        errors = [int(value) for value in re.findall(r'\.lean:(\d+):\d+: error(?:\([^)]*\))?:', output)]
        assert any(start <= line < end for line in errors), (row, output)
        assert any(phrase in output for phrase in ['unsolved goals', 'Type mismatch', 'type mismatch', 'Tactic `rfl` failed', 'Tactic `decide` proved that the proposition']), (row, output)
        row['rejection'] = 'semantic theorem failure in the required source range'
        row['additional_linter_diagnostics'] = 'unused' in output
    row.update(complete=True, whole_product_complete=False)
    guarded(stage / 'result.json').write_text(json.dumps(row, indent=2) + '\n')
    print(json.dumps(row))


if __name__ == '__main__':
    main()
