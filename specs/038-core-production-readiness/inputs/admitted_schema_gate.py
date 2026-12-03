"""Final admitted schema: independently expected contracts and fresh proof controls."""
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
assert case in ['baseline', 'benign', 'weak-root', 'axiom-root', 'empty-context', 'predeclared-context', 'forget-name', 'omit-field-type']
config = tools()
sdk = guarded(Path(config['sdk']))
plan = json.loads(read(F / 'inputs/admitted-schema-plan-001.json'))
work = guarded(P / 'registry-construction-checks' / name)
work.mkdir(parents=True, mode=0o700, exist_ok=False)
project, compiled = guarded(work / 'project'), guarded(work / 'compiled')
project.mkdir()
compiled.mkdir()
rows = []
for module in plan['model_modules']:
    relative = module.replace('.', '/') + '.lean'
    raw = read(F / 'model' / relative)
    if module == 'Core038.DeclarationValidation' and case == 'forget-name':
        text = raw.decode()
        before, after = 'entities := claimed.entities ++ [source.1]', 'entities := claimed.entities'
        assert text.count(before) == 1
        raw = text.replace(before, after, 1).encode()
    if module == 'Core038.AdmittedSchema':
        text = raw.decode()
        if case == 'benign':
            text += '\n-- Benign schema proof-source change; all independent expected roots are unchanged.\n'
        changes = {
            'empty-context': ('{registry with entities := entities}', '{registry with entities := fun _ => none}'),
            'predeclared-context': ('{registry with entities := entities}', 'registry'),
            'omit-field-type': ('∀ field ∈ fields, DeclaredType registry field.2', '∀ field ∈ fields.tail, DeclaredType registry field.2'),
        }
        if case in changes:
            before, after = changes[case]
            assert text.count(before) == 1
            text = text.replace(before, after, 1)
        if case in ['weak-root', 'axiom-root']:
            start = text.index('theorem empty_context_loses_identifier ')
            end = text.index('\nend Checks', start)
            statement = text[start + len('theorem empty_context_loses_identifier'):text.index(' := by', start)]
            replacement = 'theorem empty_context_loses_identifier : True := by trivial\n'
            if case == 'axiom-root':
                replacement = 'axiom injectedSchema' + statement + '\ntheorem empty_context_loses_identifier' + statement + ' := injectedSchema\n'
            text = text[:start] + replacement + text[end:]
        raw = text.encode()
    target = guarded(project / relative)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    rows.append(dict(module=module, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
guarded(work / 'plan.json').write_bytes(read(F / 'inputs/admitted-schema-plan-001.json'))
guarded(work / 'subject.json').write_text(json.dumps(dict(mode=mode, case=case, sources=rows,
    controller_sha256=hashlib.sha256(read(Path(__file__))).hexdigest(), sdk_archive_sha256=config['archive_sha256'],
    native_correspondence='unestablished', whole_product_complete=False), indent=2) + '\n')
env = {**os.environ, **config['environment'], 'LEAN_PATH': str(compiled), 'LEAN_NUM_THREADS': '1', 'MALLOC_ARENA_MAX': '2'}
env.pop('LD_PRELOAD', None)
if mode in ['audit', 'proof']:
    roots = json.loads(read(F / 'inputs/admitted-schema-roots.json'))
    guarded(work / 'roots.json').write_bytes(read(F / 'inputs/admitted-schema-roots.json'))
if mode == 'proof':
    from check_proofs import check_declared_proof_v2
    guarded(project / 'lakefile.toml').write_text('name = "core038_admitted_schema"\nversion = "0.0.0"\n')
    result = check_declared_proof_v2(project=project, compiled=compiled, sdk=sdk, backend=project, env=env,
        modules=plan['model_modules'], roots=roots, expected_files={row['module']: row['sha256'] for row in rows},
        out=guarded(work / 'check'), kernel_mode='selected-root-literal-replay-v2')
    print(json.dumps(dict(status=result['status'], roots=len(roots), whole_product_complete=False)))
    raise SystemExit(0)
if mode == 'audit':
    from check_proofs import theorem_audit_source_v2
    audit = theorem_audit_source_v2('Core038.AdmittedSchema', roots)
    for root in roots:
        audit = audit.replace('throwError "Wrong expected theorem type"',
                              'throwError "Wrong expected theorem type: ' + root['id'] + '"', 1)
    guarded(project / 'Audit.lean').write_text(audit)
    rows.append(dict(module='Audit'))
for row in rows:
    module = row['module']
    output = guarded(compiled / (module.replace('.', '/') + '.olean'))
    output.parent.mkdir(parents=True, exist_ok=True)
    argv = [str(sdk / 'bin/lean'), '-j1', '-s131072', '-M4096', '-R', str(project),
            '-o', str(output), str(project / (module.replace('.', '/') + '.lean'))]
    child = subprocess.run(argv, cwd=project, env=env, capture_output=True, timeout=300)
    for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
        guarded(work / (module + '.' + channel + '.txt')).write_bytes(raw)
    guarded(work / (module + '.command.json')).write_text(json.dumps(dict(argv=argv, exit_code=child.returncode)) + '\n')
    if child.returncode:
        print(child.stdout.decode(errors='replace'))
        print(child.stderr.decode(errors='replace'))
        raise SystemExit(child.returncode)
print(json.dumps(dict(status='elaborated_only' if mode == 'smoke' else 'expected_type_axiom_audit_only',
                      modules=len(rows), whole_product_complete=False)))
