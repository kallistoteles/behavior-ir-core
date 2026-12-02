"""Recheck the published-size 054 package and unchanged native source evidence."""
import json
from pathlib import Path
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import guarded

work = guarded(P / 'declaration-validation-final-check001')
work.mkdir(mode=0o700, exist_ok=False)
commands = []
for controller, mode in [('declaration_validation_result.py', 'check'),
                         ('declaration_validation_retain.py', 'check'),
                         ('value_normalization_quality.py', 'check')]:
    argv = [sys.executable, '-B', str(F / 'inputs' / controller), mode]
    child = subprocess.run(argv, cwd=R, capture_output=True, timeout=300)
    for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
        guarded(work / (controller + '.' + channel + '.txt')).write_bytes(raw)
    commands.append(dict(argv=argv, exit_code=child.returncode))
    guarded(work / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
    if child.returncode:
        print(child.stdout.decode(errors='replace'))
        print(child.stderr.decode(errors='replace'))
        raise SystemExit(child.returncode)
print(json.dumps(dict(checks=len(commands), unchanged_native_quality='017',
                      whole_product_complete=False)))
