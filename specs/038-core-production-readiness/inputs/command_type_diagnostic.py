"""Diagnose a rejected root type using unchanged compiled failed-proof inputs."""
import json
import os
from pathlib import Path
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from model_gate import tools
from nonpos_lean_probe_v2 import dependency_library_paths
from phase_profile_logic import require_closed
from check_proofs import theorem_audit_source_v2

require_closed(json.loads(read(F / 'evidence/command-construction-proof001/receipt.json')),
               json.loads(read(F / 'evidence/command-construction-proof001-source-after.json')), {1})
producer = guarded(P / 'command-construction-proofs/command059proof001')
plan = json.loads(read(producer / 'plan.json'))
for module in plan['model_modules']:
    relative = module.replace('.', '/') + '.lean'
    assert read(producer / 'project' / relative) == read(F / 'model' / relative)
label = sys.argv[1] if len(sys.argv) > 1 else 'command-type-diagnostic001'
assert label.startswith('command-type-diagnostic') and label.replace('-', '').isalnum()
work = guarded(P / label)
work.mkdir(mode=0o700, exist_ok=False)
guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
roots = json.loads(read(F / 'inputs/command-construction-roots.json'))
audit = theorem_audit_source_v2('Core038.CommandConstructionScalar', roots)
for row in roots:
    audit = audit.replace('throwError "Wrong expected theorem type"',
        'throwError "Wrong expected theorem type ' + row['id'] + ': ACTUAL {info.type}; EXPECTED {expected}"', 1)
source = guarded(work / 'Audit.lean')
source.write_text(audit)
config = tools()
env = {**os.environ, **config['environment'], 'LEAN_PATH': os.pathsep.join(map(str, [producer / 'compiled', producer / 'imports', *dependency_library_paths(Path(json.loads(read(F / 'inputs/tools.json'))['backend']))])), 'LEAN_NUM_THREADS': '1'}
argv = [str(Path(config['sdk']) / 'bin/lean'), '-j1', '-s131072', '-M4096', str(source)]
child = subprocess.run(argv, cwd=work, env=env, capture_output=True, timeout=120)
for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
    guarded(work / (channel + '.txt')).write_bytes(raw)
guarded(work / 'result.json').write_text(json.dumps(dict(argv=argv, exit_code=child.returncode,
    reused_compiled_inputs_for_diagnosis_only=True, proof_acceptance=False)) + '\n')
print(child.stdout.decode(errors='replace'))
print(child.stderr.decode(errors='replace'))
raise SystemExit(child.returncode)
