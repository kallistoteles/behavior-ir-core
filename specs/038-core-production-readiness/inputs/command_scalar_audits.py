"""Require independent exact-theorem-type and forbidden-axiom rejection."""
import json
from pathlib import Path
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded

stage = guarded(P / 'command-scalar-audits001')
stage.mkdir(mode=0o700, exist_ok=False)
guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
results = []
for case, name, expected in [('weak-root', 'command058weak001', 'Wrong expected theorem type'),
                             ('axiom-root', 'command058axiom001', 'Unexpected transitive axiom')]:
    argv = [sys.executable, '-B', str(F / 'inputs/command_scalar_proof.py'), name, 'audit', case]
    child = subprocess.run(argv, cwd=R, capture_output=True, timeout=300)
    for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
        guarded(stage / (case + '.' + channel + '.txt')).write_bytes(raw)
    row = dict(case=case, work=name, argv=argv, exit_code=child.returncode, required_rejection=expected)
    guarded(stage / (case + '.command.json')).write_text(json.dumps(row, indent=2) + '\n')
    assert child.returncode == 1
    work = P / 'command-scalar-proofs' / name
    assert json.loads(read(work / 'Core038.CommandScalar.command.json'))['exit_code'] == 0
    assert json.loads(read(work / 'Audit.command.json'))['exit_code'] == 1
    assert expected in read(work / 'Audit.stdout.txt').decode()
    assert read(work / 'roots.json') == read(F / 'inputs/command-scalar-roots.json')
    results.append(row)
    print(json.dumps(dict(case=case, rejected_at=expected)), flush=True)
guarded(stage / 'result.json').write_text(json.dumps(dict(controls=results, complete=True, whole_product_complete=False), indent=2) + '\n')
