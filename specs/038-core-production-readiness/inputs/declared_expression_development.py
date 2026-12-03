"""Development elaboration against checked imports; no fresh proof acceptance."""
import hashlib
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
from phase_profile_logic import require_closed
from model_gate import tools

name = sys.argv[1]
assert len(sys.argv) == 2 and name.isalnum()
require_closed(json.loads(read(F / 'evidence/admitted-schema-proof003/receipt.json')),
               json.loads(read(F / 'evidence/admitted-schema-proof003-source-after.json')), {0})
base = guarded(P / 'registry-construction-checks/schema060proof003')
previous = json.loads(read(base / 'check/result.json'))
assert previous['status'] == 'proved_for_declared_subject'
for module, digest in previous['source_sha256'].items():
    if module.startswith('Core038.'):
        relative = module.replace('.', '/') + '.lean'
        assert hashlib.sha256(read(F / 'model' / relative)).hexdigest() == digest
        assert read(F / 'model' / relative) == read(base / 'project' / relative)
work = guarded(P / 'declared-expression-development' / name)
work.mkdir(parents=True, mode=0o700, exist_ok=False)
project = guarded(work / 'project')
guarded(project / 'Core038').mkdir(parents=True)
source = guarded(project / 'Core038/DeclaredExpressions.lean')
raw = read(F / 'model/Core038/DeclaredExpressions.lean')
source.write_bytes(raw)
guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
guarded(work / 'subject.json').write_text(json.dumps(dict(source_sha256=hashlib.sha256(raw).hexdigest(),
    checked_import_result_sha256=hashlib.sha256(read(base / 'check/result.json')).hexdigest(),
    purpose='development_elaboration_only', fresh_kernel_acceptance=False, whole_product_complete=False), indent=2) + '\n')
config = tools()
env = {**os.environ, **config['environment'], 'LEAN_NUM_THREADS': '1', 'MALLOC_ARENA_MAX': '2',
       'LEAN_PATH': os.pathsep.join(map(str, [base / 'compiled', base / 'imports']))}
env.pop('LD_PRELOAD', None)
argv = [str(Path(config['sdk']) / 'bin/lean'), '-j1', '-s131072', '-M4096', '-R', str(project),
        '-o', str(work / 'DeclaredExpressions.olean'), str(source)]
child = subprocess.run(argv, cwd=project, env=env, capture_output=True, timeout=300)
for channel, output in [('stdout', child.stdout), ('stderr', child.stderr)]:
    guarded(work / (channel + '.txt')).write_bytes(output)
guarded(work / 'command.json').write_text(json.dumps(dict(argv=argv, exit_code=child.returncode)) + '\n')
print(child.stdout.decode(), end='')
print(child.stderr.decode(), end='', file=sys.stderr)
print(json.dumps(dict(exit_code=child.returncode, development_elaboration_only=True,
                      fresh_kernel_acceptance=False, whole_product_complete=False)))
raise SystemExit(child.returncode)
