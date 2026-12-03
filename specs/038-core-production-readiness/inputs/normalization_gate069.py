"""Fresh normalized-typing proof subjects and discriminating controls."""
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
from model_gate import tools
mode, name = sys.argv[1:3]
case = sys.argv[3] if len(sys.argv) > 3 else 'baseline'
assert mode in ['smoke', 'audit', 'proof'] and name.isalnum()
assert case in ['baseline', 'benign', 'boolean-type', 'some-type', 'conversion-image', 'weak-root', 'axiom-root']
plan = json.loads(read(F / 'inputs/normalization-plan069.json'))
roots = json.loads(read(F / 'inputs/normalization-roots069.json'))
config = tools(); sdk = guarded(Path(config['sdk']))
work = guarded(P / 'registry-construction-checks' / name)
work.mkdir(parents=True, mode=0o700, exist_ok=False)
project, compiled = guarded(work / 'project'), guarded(work / 'compiled')
project.mkdir(); compiled.mkdir()
rows = []
def replace_once(text, before, after):
    assert text.count(before) == 1
    return text.replace(before, after, 1)
for module in plan['model_modules']:
    relative = module.replace('.', '/') + '.lean'
    text = read(F / 'model' / relative).decode()
    if module == 'Core038.OperationTyping':
        if case == 'boolean-type':
            text = replace_once(text, '| .negate, [.boolean] => .ok (.boolean, [.keep])',
                '| .negate, [.boolean] => .ok (.integer, [.keep])')
        if case == 'some-type':
            text = replace_once(text, '| .someValue, [a] => .ok (.option a, [.keep])',
                '| .someValue, [a] =>\n      let _source := a\n      .ok (.boolean, [.keep])')
    if module == 'Core038.NormalizedTyping' and case == 'conversion-image':
        text = replace_once(text, 'def conversionTypes : List Core038.TypingRules.Conversion → List Ty → Option (List Ty)\n  | [], [] => some []',
            'def conversionTypes : List Core038.TypingRules.Conversion → List Ty → Option (List Ty)\n  | [.keep, .toDecimal], [.option inner, .integer] => some [.option inner, .integer]\n  | [], [] => some []')
    if module == 'Core038.NormalizationConsequencesChecks':
        if case == 'benign':
            text += '\n-- Benign changed source: all frozen expected roots must recheck.\n'
        if case in ['weak-root', 'axiom-root']:
            start = text.index('theorem integer_conversion_preimage ')
            end = text.index('\nend Core038.NormalizationConsequences.Checks', start)
            statement = text[start + len('theorem integer_conversion_preimage'):text.index(' := by', start)]
            replacement = 'theorem integer_conversion_preimage : True := by trivial\n'
            if case == 'axiom-root':
                replacement = 'axiom injectedConversion' + statement + '\ntheorem integer_conversion_preimage' + statement + ' := injectedConversion\n'
            text = text[:start] + replacement + text[end:]
    raw = text.encode(); target = guarded(project / relative)
    target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
    rows.append(dict(module=module, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
guarded(work / 'roots.json').write_bytes(read(F / 'inputs/normalization-roots069.json'))
guarded(work / 'plan.json').write_bytes(read(F / 'inputs/normalization-plan069.json'))
out = guarded(P / 'tmp' / (name + '-proof-output'))
guarded(work / 'subject.json').write_text(json.dumps(dict(mode=mode, case=case, sources=rows,
    check_output=str(out), controller_sha256=hashlib.sha256(read(Path(__file__))).hexdigest(),
    sdk_archive_sha256=config['archive_sha256'], native_correspondence='unestablished',
    whole_product_complete=False), indent=2) + '\n')
env = {**os.environ, **config['environment'], 'LEAN_PATH': str(compiled),
    'LEAN_NUM_THREADS': '1', 'MALLOC_ARENA_MAX': '2'}
env.pop('LD_PRELOAD', None)
if mode == 'proof':
    from proof_check_cached_tool import check_declared_proof_v2
    guarded(project / 'lakefile.toml').write_text('name = "core038_normalization_consequences"\nversion = "0.0.0"\n')
    result = check_declared_proof_v2(project=project, compiled=compiled, sdk=sdk, backend=project,
        env=env, modules=plan['model_modules'], roots=roots,
        expected_files={row['module']: row['sha256'] for row in rows}, out=out,
        kernel_mode='selected-root-literal-replay-v2', replay_cache=dict(python=sys.executable,
            helper=str(F / 'inputs/replay_tool_cache.py'), policy=str(F / 'inputs/replay-tool-cache-001.json')))
    print(json.dumps(dict(status=result['status'], roots=len(roots), whole_product_complete=False)))
    raise SystemExit(0)
if mode == 'audit':
    from proof_check_cached_tool import theorem_audit_source_v2
    guarded(project / 'Audit.lean').write_text(theorem_audit_source_v2('Core038.NormalizationConsequencesChecks', roots))
    rows.append(dict(module='Audit'))
for row in rows:
    module = row['module']; target = guarded(compiled / (module.replace('.', '/') + '.olean'))
    target.parent.mkdir(parents=True, exist_ok=True)
    argv = [str(sdk / 'bin/lean'), '-j1', '-s131072', '-M4096', '-R', str(project),
        '-o', str(target), str(project / (module.replace('.', '/') + '.lean'))]
    child = subprocess.run(argv, cwd=project, env=env, capture_output=True, timeout=300)
    for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
        guarded(work / (module + '.' + channel + '.txt')).write_bytes(raw)
    guarded(work / (module + '.command.json')).write_text(json.dumps(dict(argv=argv, exit_code=child.returncode)) + '\n')
    if child.returncode:
        print(child.stdout.decode(), end=''); print(child.stderr.decode(), end='', file=sys.stderr)
        raise SystemExit(child.returncode)
print(json.dumps(dict(status='elaborated_only' if mode == 'smoke' else 'expected_type_axiom_audit_only',
    modules=len(rows), whole_product_complete=False)))
