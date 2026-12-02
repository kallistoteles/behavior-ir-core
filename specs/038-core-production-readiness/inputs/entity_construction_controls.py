"""Require genuine semantic/type/axiom rejection; a generic failure is insufficient."""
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

CASES = [
    ('lose-reference', 'entity056loseref001', 'accepted_reference'),
    ('skip-identity', 'entity056skipid001', 'candidate_id_first'),
    ('ignore-errors', 'entity056ignore001', 'candidate_iff_no_errors'),
    ('reserve-invalid', 'entity056reserve001', 'rejected_does_not_reserve'),
    ('reject-option-entity', 'entity056option001', 'option_entity_allowed'),
    ('forget-problem', 'entity056forget001', 'clean_preserved'),
    ('overwrite-entity', 'entity056overwrite001', 'built_entity_skips_fields'),
    ('allow-exact', 'entity056exact001', 'exact_field_rejected'),
    ('weak-root', 'entity056weak001', 'Wrong expected theorem type: EC18'),
    ('axiom-root', 'entity056axiom001', 'Unexpected transitive axiom'),
]


def load(path):
    return json.loads(read(guarded(path)))


def main():
    stage_name, group_text, version_text = sys.argv[1:4]
    assert len(sys.argv) == 4 and stage_name.isalnum()
    group, version = int(group_text), int(version_text)
    assert group in [1, 2, 3] and 2 <= version <= 9
    selected = CASES[(group - 1) * 4:group * 4]
    stage = guarded(P / stage_name)
    stage.mkdir(mode=0o700, exist_ok=False)
    guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
    results = []
    for case, base_name, expected in selected:
        name = base_name[:-3] + f'{version:03d}'
        mode = 'audit' if case in ['weak-root', 'axiom-root'] else 'smoke'
        argv = [sys.executable, '-B', str(F / 'inputs/entity_construction_gate.py'), mode, name, case]
        child = subprocess.run(argv, cwd=R, capture_output=True, timeout=300)
        for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
            guarded(stage / (case + '.' + channel + '.txt')).write_bytes(raw)
        row = dict(case=case, work=name, argv=argv, exit_code=child.returncode, required_rejection=expected)
        guarded(stage / (case + '.command.json')).write_text(json.dumps(row, indent=2) + '\n')
        assert child.returncode == 1, row
        work = guarded(P / 'entity-construction-checks' / name)
        if mode == 'audit':
            assert load(work / 'Core038.EntityConstruction.command.json')['exit_code'] == 0
            assert load(work / 'Audit.command.json')['exit_code'] == 1
            assert expected in read(work / 'Audit.stdout.txt').decode(), row
            row['rejection'] = 'independent theorem-type/axiom audit'
        else:
            assert load(work / 'Core038.EntityConstruction.command.json')['exit_code'] == 1
            source = read(work / 'project/Core038/EntityConstruction.lean').decode().splitlines()
            start = next(index + 1 for index, line in enumerate(source) if line.startswith('theorem ' + expected + ' '))
            end = next((index + 1 for index, line in enumerate(source) if index + 1 > start and line.startswith('theorem ')), len(source) + 1)
            output = read(work / 'Core038.EntityConstruction.stdout.txt').decode()
            error_lines = [int(value) for value in re.findall(r'\.lean:(\d+):\d+: error(?:\([^)]*\))?:', output)]
            assert any(start <= line < end for line in error_lines), (row, output)
            assert any(phrase in output for phrase in ['unsolved goals', 'Type mismatch', 'type mismatch', 'Tactic `rfl` failed']), (row, output)
            row['rejection'] = 'failed semantic theorem at its declared source range'
            row['additional_linter_diagnostics'] = 'unused' in output
        results.append(row)
        guarded(stage / 'result.json').write_text(json.dumps(dict(group=group, controls=results, complete=False, whole_product_complete=False), indent=2) + '\n')
        print(json.dumps(dict(case=case, rejected_at=expected)), flush=True)
    result = dict(group=group, controls=results, complete=True, whole_product_complete=False)
    guarded(stage / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(controls=len(results), all_required_rejections=True, whole_product_complete=False)))


if __name__ == '__main__':
    main()
