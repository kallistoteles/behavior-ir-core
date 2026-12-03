"""Serial supervised semantic/audit controls with exact rejection qualification."""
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
from phase_profile_logic import require_closed

CASES = [
    ('boolean-type', 'Core038.NormalizationConsequences', 'ordinary_boolean_result'),
    ('some-type', 'Core038.NormalizationConsequences', 'ordinary_some_shape'),
    ('conversion-image', 'Core038.NormalizationConsequences', 'normalized_value_or'),
    ('weak-root', 'Audit', 'Wrong expected theorem type'),
    ('axiom-root', 'Audit', 'Unexpected transitive axiom'),
]

def main():
    assert len(sys.argv) == 1 and not guarded(P / 'active-tree.json').exists()
    stage = guarded(P / 'normalization-controls069004')
    stage.mkdir(mode=0o700, exist_ok=False)
    guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
    results = []
    for case, module, expected in CASES:
        if case != 'axiom-root':
            previous = json.loads(read(P / 'normalization-controls069003/result.json'))
            assert not previous['complete'] and len(previous['controls']) == 4
            rows = [row for row in previous['controls'] if row['case'] == case]
            assert len(rows) == 1
            results.append(rows[0])
            continue
        suffix = '002'
        run = 'normalization-control-' + case + suffix
        name = 'normalization069' + case.replace('-', '') + suffix
        mode = 'audit' if module == 'Audit' else 'smoke'
        argv = [sys.executable, '-B', str(F / 'inputs/run.py'), '--phase43', '--data-reserve3824', run,
            sys.executable, '-B', str(F / 'inputs/normalization_gate069.py'), mode, name, case]
        child = subprocess.run(argv, cwd=R, capture_output=True, timeout=3650)
        for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
            guarded(stage / (case + '.' + channel + '.txt')).write_bytes(raw)
        guarded(stage / (case + '.command.json')).write_text(json.dumps(dict(argv=argv, exit_code=child.returncode)) + '\n')
        assert child.returncode == 0
        receipt = json.loads(read(F / 'evidence' / run / 'receipt.json'))
        after = json.loads(read(F / 'evidence' / (run + '-source-after.json')))
        require_closed(receipt, after, {1})
        work = guarded(P / 'registry-construction-checks' / name)
        assert read(work / 'roots.json') == read(F / 'inputs/normalization-roots069.json')
        command = json.loads(read(work / (module + '.command.json')))
        output = read(work / (module + '.stdout.txt')).decode()
        assert command['exit_code'] == 1
        if module == 'Audit':
            assert expected in output
            assert json.loads(read(work / 'Core038.NormalizationConsequencesChecks.command.json'))['exit_code'] == 0
        else:
            source = read(work / 'project' / (module.replace('.', '/') + '.lean')).decode().splitlines()
            start = next(i + 1 for i, line in enumerate(source) if line.startswith('theorem ' + expected + ' '))
            end = next((i + 1 for i, line in enumerate(source) if i + 1 > start and line.startswith('theorem ')), len(source) + 1)
            errors = [int(value) for value in re.findall(r'\.lean:(\d+):\d+: error(?:\([^)]*\))?:', output)]
            assert any(start <= line < end for line in errors)
            assert any(message in output for message in ['unsolved goals', 'Type mismatch', 'type mismatch',
                'Tactic `rfl` failed', 'Tactic `decide` proved that the proposition'])
        row = dict(case=case, run=run, work=name, module=module, required_rejection=expected,
            exit_code=receipt['exit_code'], stop_reason=receipt['stop_reason'])
        results.append(row)
        guarded(stage / 'result.json').write_text(json.dumps(dict(complete=False, controls=results), indent=2) + '\n')
        storageArgv = [sys.executable, '-B', str(F / 'inputs/normalization_storage069.py'), run, name, '1']
        stored = subprocess.run(storageArgv, cwd=R, capture_output=True, timeout=90)
        for channel, raw in [('stdout', stored.stdout), ('stderr', stored.stderr)]:
            guarded(stage / (case + '.storage.' + channel + '.txt')).write_bytes(raw)
        guarded(stage / (case + '.storage.command.json')).write_text(json.dumps(dict(argv=storageArgv, exit_code=stored.returncode)) + '\n')
        assert stored.returncode == 0
        print(json.dumps(row), flush=True)
    guarded(stage / 'result.json').write_text(json.dumps(dict(complete=True, controls=results), indent=2) + '\n')

if __name__ == '__main__':
    main()
