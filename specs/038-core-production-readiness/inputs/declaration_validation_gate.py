"""Independent type-resolution model checks using the pinned existing checker."""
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
assert mode in ['smoke', 'audit', 'proof'] and name.replace('-', '').isalnum()
assert case in ['baseline', 'benign', 'weak-root', 'axiom-root', 'drop-operation-error',
                'allow-nondecimal-scale', 'discard-scale-candidate', 'forget-invalid-name', 'ignore-errors']
config = tools()
sdk = guarded(Path(config['sdk']))
plan = json.loads(read(F / 'inputs/declaration-validation-001.json'))
work = guarded(P / 'declaration-validation-checks' / name)
work.mkdir(parents=True, mode=0o700, exist_ok=False)
project, compiled = guarded(work / 'project'), guarded(work / 'compiled')
project.mkdir()
compiled.mkdir()
rows = []
for module in plan['model_modules']:
    relative = module.replace('.', '/') + '.lean'
    raw = read(F / 'model' / relative)
    if module == 'Core038.DeclarationValidation':
        text = raw.decode()
        if case == 'benign':
            text += '\n-- Benign changed declaration source; independently recheck all roots.\n'
        mutations = {
            'drop-operation-error': ('(later.1, problem location "DECODE_ERROR" ("unknown operation `" ++ op ++ "`") :: later.2)', '(later.1, later.2)'),
            'allow-nondecimal-scale': ('if underlying ≠ .decimal then', 'if False then'),
            'discard-scale-candidate': ('if parsed.2.isEmpty && validPermissions then some', 'if parsed.2.isEmpty && validPermissions && scaled.2.isEmpty then some'),
            'forget-invalid-name': ('{claimed with enums := claimed.enums ++ checked.candidate.toList, problems := claimed.problems ++ checked.problems}', '{claimed with claimed := if checked.candidate.isSome then claimed.claimed else state.claimed, enums := claimed.enums ++ checked.candidate.toList, problems := claimed.problems ++ checked.problems}'),
            'ignore-errors': ('if state.problems = [] then .ok state else .error state.problems', '.ok state'),
        }
        if case in mutations:
            before, after = mutations[case]
            assert text.count(before) == 1
            text = text.replace(before, after, 1)
        if case in ['weak-root', 'axiom-root']:
            start = text.index('theorem invalid_scale_retains_candidate ')
            end = text.index('\nend Core038.DeclarationValidation', start)
            statement = text[start + len('theorem invalid_scale_retains_candidate'):text.index(' := by', start)]
            replacement = 'theorem invalid_scale_retains_candidate : True := by trivial\n'
            if case == 'axiom-root':
                replacement = 'axiom injectedValidation' + statement + '\ntheorem invalid_scale_retains_candidate' + statement + ' := injectedValidation name location scale\n'
            text = text[:start] + replacement + text[end:]
        raw = text.encode()
    target = guarded(project / relative)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    rows.append(dict(module=module, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
guarded(work / 'plan.json').write_bytes(read(F / 'inputs/declaration-validation-001.json'))
guarded(work / 'subject.json').write_text(json.dumps(dict(mode=mode, case=case, sources=rows,
    controller_sha256=hashlib.sha256(read(Path(__file__))).hexdigest(),
    sdk_archive_sha256=config['archive_sha256'], native_correspondence='unestablished',
    whole_product_complete=False), indent=2) + '\n')
env = dict(os.environ)
env.update(config['environment'])
env.update(LEAN_PATH=str(compiled), LEAN_NUM_THREADS='1', MALLOC_ARENA_MAX='2')
env.pop('LD_PRELOAD', None)
if mode in ['audit', 'proof']:
    roots = json.loads(read(F / 'inputs/declaration-validation-roots.json'))
    guarded(work / 'roots.json').write_bytes(read(F / 'inputs/declaration-validation-roots.json'))
if mode == 'proof':
    from check_proofs import check_declared_proof_v2
    guarded(project / 'lakefile.toml').write_text('name = "core038_resolution"\nversion = "0.0.0"\n')
    result = check_declared_proof_v2(project=project, compiled=compiled, sdk=sdk,
        backend=project, env=env, modules=plan['model_modules'], roots=roots,
        expected_files={x['module']: x['sha256'] for x in rows},
        out=guarded(work / 'check'), kernel_mode='selected-root-literal-replay-v2')
    print(json.dumps(dict(status=result['status'], roots=len(roots), whole_product_complete=False)))
    raise SystemExit(0)
if mode == 'audit':
    from check_proofs import theorem_audit_source_v2
    guarded(project / 'Audit.lean').write_text(theorem_audit_source_v2('Core038.DeclarationValidation', roots))
    rows.append(dict(module='Audit'))
for row in rows:
    module = row['module']
    output = guarded(compiled / (module.replace('.', '/') + '.olean'))
    output.parent.mkdir(parents=True, exist_ok=True)
    argv = [str(sdk / 'bin/lean'), '-j1', '-s131072', '-M4096', '-R', str(project),
            '-o', str(output), str(project / (module.replace('.', '/') + '.lean'))]
    child = subprocess.run(argv, env=env, cwd=project, capture_output=True, timeout=300)
    for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
        guarded(work / (module + '.' + channel + '.txt')).write_bytes(raw)
    guarded(work / (module + '.command.json')).write_text(json.dumps(dict(argv=argv, exit_code=child.returncode)) + '\n')
    if child.returncode:
        print(child.stdout.decode(errors='replace'))
        print(child.stderr.decode(errors='replace'))
        raise SystemExit(child.returncode)
print(json.dumps(dict(status='elaborated_only' if mode == 'smoke' else 'expected_type_axiom_audit_only',
                      modules=len(rows), whole_product_complete=False)))
