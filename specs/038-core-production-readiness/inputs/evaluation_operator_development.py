"""Elaborate new operator laws against source-checked compiled dependencies only."""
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
require_closed(json.loads(read(F / 'evidence/query-evaluation-proof002/receipt.json')),
    json.loads(read(F / 'evidence/query-evaluation-proof002-source-after.json')), {0})
base = guarded(P / 'registry-construction-checks/query063proof002')
previous = json.loads(read(base / 'check/result.json'))
assert previous['status'] == 'proved_for_declared_subject'
for module, checksum in previous['source_sha256'].items():
    if module.startswith('Core038.'):
        relative = module.replace('.', '/') + '.lean'
        raw = read(F / 'model' / relative)
        assert hashlib.sha256(raw).hexdigest() == checksum
        assert raw == read(base / 'project' / relative)
work = guarded(P / 'evaluation-operator-development' / name)
work.mkdir(parents=True, mode=0o700, exist_ok=False)
project, compiled = guarded(work / 'project'), guarded(work / 'compiled')
guarded(project / 'Core038').mkdir(parents=True)
compiled.mkdir()
imports = []
for module in previous['source_sha256']:
    if module.startswith('Core038.'):
        relative = module.replace('.', '/') + '.olean'
        origin, target = guarded(base / 'compiled' / relative), guarded(compiled / relative)
        raw = read(origin)
        target.parent.mkdir(parents=True, exist_ok=True)
        os.link(origin, target)
        assert read(target) == raw
        imports.append(dict(module=module, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
modules = ['Core038.EvaluationOperators', 'Core038.EvaluationOperatorChecks']
rows = []
for module in modules:
    relative = module.replace('.', '/') + '.lean'
    source = guarded(F / 'model' / relative)
    if source.exists():
        raw = read(source)
        guarded(project / relative).write_bytes(raw)
        rows.append(dict(module=module, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
guarded(work / 'subject.json').write_text(json.dumps(dict(sources=rows,
    checked_import_result_sha256=hashlib.sha256(read(base / 'check/result.json')).hexdigest(),
    checked_import_sources=previous['source_sha256'], linked_development_imports=imports,
    development_elaboration_only=True,
    fresh_kernel_acceptance=False, whole_product_complete=False), indent=2) + '\n')
config = tools()
env = {**os.environ, **config['environment'], 'LEAN_NUM_THREADS': '1', 'MALLOC_ARENA_MAX': '2',
    'LEAN_PATH': os.pathsep.join(map(str, [compiled, base / 'compiled', base / 'imports']))}
env.pop('LD_PRELOAD', None)
for row in rows:
    module = row['module']
    target = guarded(compiled / (module.replace('.', '/') + '.olean'))
    target.parent.mkdir(parents=True, exist_ok=True)
    argv = [str(Path(config['sdk']) / 'bin/lean'), '-j1', '-s131072', '-M4096', '-R', str(project),
        '-o', str(target), str(project / (module.replace('.', '/') + '.lean'))]
    child = subprocess.run(argv, cwd=project, env=env, capture_output=True, timeout=300)
    for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
        guarded(work / (module + '.' + channel + '.txt')).write_bytes(raw)
    guarded(work / (module + '.command.json')).write_text(json.dumps(dict(argv=argv, exit_code=child.returncode)) + '\n')
    print(child.stdout.decode(), end='')
    print(child.stderr.decode(), end='', file=sys.stderr)
    if child.returncode:
        raise SystemExit(child.returncode)
assert rows
print(json.dumps(dict(modules=len(rows), development_elaboration_only=True,
    fresh_kernel_acceptance=False, whole_product_complete=False)))
