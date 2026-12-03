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
    ('forget-name', 'command059forget001', 'name_reserved'),
    ('drop-name-errors', 'command059names001', 'named_problems_prefix'),
    ('allow-reference', 'command059ref001', 'reference_priority'),
    ('skip-sort', 'command059sort001', 'candidate_fields_sorted'),
    ('count-saturates', 'command059count001', 'count_rejects'),
    ('wrong-tag', 'command059tag001', 'message_domain'),
    ('drop-name-group', 'command059group001', 'name_sources_exact'),
    ('ignore-errors', 'command059ignore001', 'errors_prevent_acceptance'),
    ('weak-root', 'command059weak001', 'Wrong expected theorem type'),
    ('axiom-root', 'command059axiom001', 'Unexpected transitive axiom'),
]


def load(path):
    return json.loads(read(guarded(path)))


def main():
    stage_name, group_text, version_text = sys.argv[1:4]
    assert len(sys.argv) == 4 and stage_name.isalnum()
    group, version = int(group_text), int(version_text)
    assert group in [1, 2, 3] and 1 <= version <= 9
    selected = CASES[(group - 1) * 4:group * 4]
    stage = guarded(P / stage_name)
    stage.mkdir(mode=0o700, exist_ok=False)
    guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
    results = []
    for case, base_name, expected in selected:
        name = base_name[:-3] + f'{version:03d}'
        mode = 'audit' if case in ['weak-root', 'axiom-root'] else 'smoke'
        argv = [sys.executable, '-B', str(F / 'inputs/command_construction_proof.py'), name, mode, case]
        child = subprocess.run(argv, cwd=R, capture_output=True, timeout=300)
        for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
            guarded(stage / (case + '.' + channel + '.txt')).write_bytes(raw)
        row = dict(case=case, work=name, argv=argv, exit_code=child.returncode, required_rejection=expected)
        guarded(stage / (case + '.command.json')).write_text(json.dumps(row, indent=2) + '\n')
        assert child.returncode == 1, row
        work = guarded(P / 'command-construction-proofs' / name)
        if mode == 'audit':
            assert load(work / 'Core038.CommandConstructionScalar.command.json')['exit_code'] == 0
            assert load(work / 'Audit.command.json')['exit_code'] == 1
            assert expected in read(work / 'Audit.stdout.txt').decode(), row
            row['rejection'] = 'independent theorem-type/axiom audit'
        else:
            assert load(work / 'Core038.CommandConstruction.command.json')['exit_code'] == 1
            source = read(work / 'project/Core038/CommandConstruction.lean').decode().splitlines()
            start = next(index + 1 for index, line in enumerate(source) if line.startswith('theorem ' + expected + ' '))
            end = next((index + 1 for index, line in enumerate(source) if index + 1 > start and line.startswith('theorem ')), len(source) + 1)
            output = read(work / 'Core038.CommandConstruction.stdout.txt').decode()
            error_lines = [int(value) for value in re.findall(r'\.lean:(\d+):\d+: error(?:\([^)]*\))?:', output)]
            assert any(start <= line < end for line in error_lines), (row, output)
            assert any(phrase in output for phrase in ['unsolved goals', 'Type mismatch', 'type mismatch', 'Tactic `rfl` failed', 'Tactic `decide` proved that the proposition']), (row, output)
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
