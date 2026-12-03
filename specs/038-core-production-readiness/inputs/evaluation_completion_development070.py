"""Development only: normalized typing consequences against checked source imports."""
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
cache_from = sys.argv[2] if len(sys.argv) == 3 else None
assert len(sys.argv) in [2,3] and name.isalnum()
if cache_from is not None:
    assert cache_from.startswith('completion070dev') and cache_from[len('completion070dev'):].isdigit()
require_closed(json.loads(read(F / 'evidence/evaluation-operator-proof001/receipt.json')),
    json.loads(read(F / 'evidence/evaluation-operator-proof001-source-after.json')), {0})
require_closed(json.loads(read(F / 'evidence/evaluation-operator-development019/receipt.json')),
    json.loads(read(F / 'evidence/evaluation-operator-development019-source-after.json')), {0})
previous = json.loads(read(P / 'tmp/operator068proof001-proof-output/result.json'))
base = guarded(P / 'evaluation-operator-development/operator068dev019')
work = guarded(P / 'evaluation-completion070' / name)
work.mkdir(parents=True, mode=0o700, exist_ok=False)
project, compiled = guarded(work / 'project'), guarded(work / 'compiled')
guarded(project / 'Core038').mkdir(parents=True)
compiled.mkdir()
imports = []
for module, checksum in previous['source_sha256'].items():
    if not module.startswith('Core038.') or module in ['Core038.EvaluationOperators', 'Core038.EvaluationOperatorChecks']:
        continue
    relative = module.replace('.', '/')
    source = read(F / 'model' / (relative + '.lean'))
    assert hashlib.sha256(source).hexdigest() == checksum
    original, target = guarded(base / 'compiled' / (relative + '.olean')), guarded(compiled / (relative + '.olean'))
    raw = read(original)
    target.parent.mkdir(parents=True, exist_ok=True)
    os.link(original, target)
    assert read(target) == raw
    imports.append(dict(module=module, source_sha256=checksum, compiled_sha256=hashlib.sha256(raw).hexdigest()))
guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
rows = []
for module in ['Core038.EvaluationOperators', 'Core038.EvaluationOperatorChecks', 'Core038.NormalizationConsequences', 'Core038.NormalizationConsequencesChecks']:
    relative = module.replace('.', '/') + '.lean'
    source = guarded(F / 'model' / relative)
    if source.exists():
        raw = read(source)
        guarded(project / relative).write_bytes(raw)
        rows.append(dict(module=module, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
if cache_from is not None:
    index = int(cache_from[len('completion070dev'):])
    assert cache_from == f'completion070dev{index:03d}'
    origin_run = f'evaluation-completion070-dev{index:03d}'
    require_closed(json.loads(read(F / 'evidence' / origin_run / 'receipt.json')),
        json.loads(read(F / 'evidence' / (origin_run + '-source-after.json'))), {0,1})
    origin = guarded(P / 'evaluation-completion070' / cache_from)
    source_rows = {row['module']: row for row in json.loads(read(origin / 'subject.json'))['sources']}
    for module in ['Core038.EvaluationOperators', 'Core038.EvaluationOperatorChecks', 'Core038.NormalizationConsequences']:
        relative = module.replace('.', '/')
        source = read(F / 'model' / (relative + '.lean'))
        assert source == read(origin / 'project' / (relative + '.lean')), 'DevelopmentCacheSourceMismatch'
        assert hashlib.sha256(source).hexdigest() == source_rows[module]['sha256']
        assert json.loads(read(origin / (module + '.command.json')))['exit_code'] == 0
        old = guarded(origin / 'compiled' / (relative + '.olean'))
        target = guarded(compiled / (relative + '.olean'))
        target.parent.mkdir(parents=True, exist_ok=True)
        raw = read(old); os.link(old, target); assert read(target) == raw
        imports.append(dict(module=module, source_sha256=source_rows[module]['sha256'],
            compiled_sha256=hashlib.sha256(raw).hexdigest(), source_run=origin_run))
guarded(work / 'subject.json').write_text(json.dumps(dict(cache_from=cache_from, sources=rows, imports=imports,
    development_elaboration_only=True, fresh_kernel_acceptance=False, whole_product_complete=False), indent=2) + '\n')
config = tools()
env = {**os.environ, **config['environment'], 'LEAN_NUM_THREADS': '1', 'MALLOC_ARENA_MAX': '2', 'LEAN_PATH': str(compiled)}
env.pop('LD_PRELOAD', None)
selected_rows = rows if cache_from is None else [row for row in rows if row['module'] == 'Core038.NormalizationConsequencesChecks']
for row in selected_rows:
    module = row['module']
    relative = module.replace('.', '/')
    target = guarded(compiled / (relative + '.olean'))
    target.parent.mkdir(parents=True, exist_ok=True)
    argv = [str(Path(config['sdk']) / 'bin/lean'), '-j1', '-s131072', '-M4096', '-R', str(project),
        '-o', str(target), str(project / (relative + '.lean'))]
    child = subprocess.run(argv, cwd=project, env=env, capture_output=True, timeout=300)
    for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
        guarded(work / (module + '.' + channel + '.txt')).write_bytes(raw)
    guarded(work / (module + '.command.json')).write_text(json.dumps(dict(argv=argv, exit_code=child.returncode)) + '\n')
    print(child.stdout.decode(), end=''); print(child.stderr.decode(), end='', file=sys.stderr)
    if child.returncode:
        raise SystemExit(child.returncode)
print(json.dumps(dict(source_modules=len(rows), compiled_modules=len(selected_rows), reused_modules=len(imports), development_elaboration_only=True, fresh_kernel_acceptance=False)))
