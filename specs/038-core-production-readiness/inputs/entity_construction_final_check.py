"""Final complete 056 package/result and unchanged native-source recheck."""
import json
from pathlib import Path
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed

require_closed(json.loads(read(F / 'evidence/entity-construction-retain001/receipt.json')),
               json.loads(read(F / 'evidence/entity-construction-retain001-source-after.json')), {0})
work = guarded(P / 'entity-construction-final-check001')
work.mkdir(mode=0o700, exist_ok=False)
guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
commands = []
for controller in ['entity_construction_result.py', 'entity_construction_retain.py', 'value_normalization_quality.py']:
    argv = [sys.executable, '-B', str(F / 'inputs' / controller), 'check']
    child = subprocess.run(argv, cwd=R, capture_output=True, timeout=300)
    for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
        guarded(work / (controller + '.' + channel + '.txt')).write_bytes(raw)
    commands.append(dict(argv=argv, exit_code=child.returncode))
    guarded(work / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
    if child.returncode:
        print(child.stdout.decode(errors='replace'))
        print(child.stderr.decode(errors='replace'))
        raise SystemExit(child.returncode)
print(json.dumps(dict(checks=len(commands), unchanged_native_quality='017', whole_product_complete=False)))
