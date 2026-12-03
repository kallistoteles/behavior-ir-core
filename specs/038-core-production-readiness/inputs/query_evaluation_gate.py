"""Effectful query semantics: independent contracts and fresh proof controls."""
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
assert case in ['baseline', 'benign', 'weak-root', 'axiom-root', 'drop-events', 'set-eager', 'reorder', 'source-op', 'legacy-phase', 'bool-any', 'count-bound']
config = tools()
sdk = guarded(Path(config['sdk']))
plan = json.loads(read(F / 'inputs/query-evaluation-plan-001.json'))
work = guarded(P / 'registry-construction-checks' / name)
work.mkdir(parents=True, mode=0o700, exist_ok=False)
project, compiled = guarded(work / 'project'), guarded(work / 'compiled')
project.mkdir()
compiled.mkdir()
rows = []
for module in plan['model_modules']:
    relative = module.replace('.', '/') + '.lean'
    raw = read(F / 'model' / relative)
    if module in ['Core038.Expressions', 'Core038.Relational']:
        text = raw.decode()
        changes = {
            'drop-events': ('Core038.Relational', '  | candidate :: rest =>\n    Sequencing.bind (accepts query candidate) (fun included =>', '  | candidate :: rest =>\n    let observed := accepts query candidate\n    Sequencing.bind {observed with events := []} (fun included =>'),
            'set-eager': ('Core038.Relational', 'Sequencing.bind (accepts b candidate) (fun y => Sequencing.pure (setBoolean op x y))', 'if op = .union ∧ x = true then Sequencing.pure true else\n        Sequencing.bind (accepts b candidate) (fun y => Sequencing.pure (setBoolean op x y))'),
            'reorder': ('Core038.Relational', 'if included then candidate :: later else later', 'if included then later ++ [candidate] else later'),
            'source-op': ('Core038.Expressions', '| .set op a b => .set op (compileQuery context a) (compileQuery context b)', '| .set op a b =>\n        let _operator := op\n        .set .union (compileQuery context a) (compileQuery context b)'),
            'legacy-phase': ('Core038.Expressions', 'let phase := if context.current then context.phase else Phase.before', 'let phase := context.phase'),
            'bool-any': ('Core038.Expressions', '| .any => Sequencing.bind (Core038.Relational.anyAll true asBool rows)', '| .any => Sequencing.bind (Core038.Relational.anyAll false asBool rows)'),
            'count-bound': ('Core038.Expressions', 'if IntValid n then Sequencing.pure (.integer n) else failure context info .countOverflow', 'if n = n then Sequencing.pure (.integer n) else failure context info .countOverflow'),
        }
        if case in changes and changes[case][0] == module:
            _, before, after = changes[case]
            assert text.count(before) == 1
            text = text.replace(before, after, 1)
        raw = text.encode()
    if module == 'Core038.QueryEvaluation':
        text = raw.decode()
        if case == 'benign':
            text += '\n-- Benign query proof-source change; all independent expected roots are unchanged.\n'
        if case in ['weak-root', 'axiom-root']:
            start = text.index('theorem difference_count_typed ')
            end = text.index('\ntheorem boolean_folds_typed', start)
            statement = text[start + len('theorem difference_count_typed'):text.index(' := by', start)]
            replacement = 'theorem difference_count_typed : True := by trivial\n'
            if case == 'axiom-root':
                replacement = 'axiom injectedQuery' + statement + '\ntheorem difference_count_typed' + statement + ' := injectedQuery\n'
            text = text[:start] + replacement + text[end:]
        raw = text.encode()
    target = guarded(project / relative)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    rows.append(dict(module=module, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()))
guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
tooling = guarded(work / 'tooling')
tooling.mkdir()
for filename in ['proof_check_cached_tool.py', 'replay_tool_cache.py', 'replay-tool-cache-001.json']:
    guarded(tooling / filename).write_bytes(read(F / 'inputs' / filename))
guarded(tooling / 'original_check_proofs.py').write_bytes(read(R / 'experiments/transition-study036/check_proofs.py'))
guarded(tooling / 'source-frame.json').write_bytes(read(F / 'evidence/replay-tool-cache-source063001.json'))
guarded(work / 'plan.json').write_bytes(read(F / 'inputs/query-evaluation-plan-001.json'))
guarded(work / 'subject.json').write_text(json.dumps(dict(mode=mode, case=case, sources=rows,
    controller_sha256=hashlib.sha256(read(Path(__file__))).hexdigest(), sdk_archive_sha256=config['archive_sha256'],
    native_correspondence='unestablished', whole_product_complete=False), indent=2) + '\n')
env = {**os.environ, **config['environment'], 'LEAN_PATH': str(compiled), 'LEAN_NUM_THREADS': '1', 'MALLOC_ARENA_MAX': '2'}
env.pop('LD_PRELOAD', None)
if mode in ['audit', 'proof']:
    roots = json.loads(read(F / 'inputs/query-evaluation-roots.json'))
    guarded(work / 'roots.json').write_bytes(read(F / 'inputs/query-evaluation-roots.json'))
if mode == 'proof':
    from proof_check_cached_tool import check_declared_proof_v2
    guarded(project / 'lakefile.toml').write_text('name = "core038_query_evaluation"\nversion = "0.0.0"\n')
    result = check_declared_proof_v2(project=project, compiled=compiled, sdk=sdk, backend=project, env=env,
        modules=plan['model_modules'], roots=roots, expected_files={row['module']: row['sha256'] for row in rows},
        out=guarded(work / 'check'), kernel_mode='selected-root-literal-replay-v2',
        replay_cache=dict(python=sys.executable, helper=str(F / 'inputs/replay_tool_cache.py'), policy=str(F / 'inputs/replay-tool-cache-001.json')))
    print(json.dumps(dict(status=result['status'], roots=len(roots), whole_product_complete=False)))
    raise SystemExit(0)
if mode == 'audit':
    from check_proofs import theorem_audit_source_v2
    audit = theorem_audit_source_v2('Core038.QueryEvaluation', roots)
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
