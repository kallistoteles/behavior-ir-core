"""Check the untouched production-generated classifier against independent semantics."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed
from model_gate import tools
from nonpos_lean_probe_v2 import dependency_library_paths


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(read(guarded(path)))


name, mode = sys.argv[1:3]
case = sys.argv[3] if len(sys.argv) > 3 else 'baseline'
assert name.isalnum() and mode in ['smoke', 'audit', 'proof']
assert case in ['baseline', 'benign', 'weak-root', 'axiom-root', 'forget-name', 'drop-name-errors', 'allow-reference', 'skip-sort', 'count-saturates', 'wrong-tag', 'drop-name-group', 'ignore-errors']
plan_path = guarded(Path(sys.argv[4])) if len(sys.argv) > 4 else F / 'inputs/command-construction-proof-plan-001.json'
plan_path.relative_to(F / 'inputs')
plan = load(plan_path)
if 'variant' in plan:
    from command_variant_bridge import verify_variant
    variant = plan['variant']
    root, projection = verify_variant(variant['name'], variant['case'])
    assert sha(read(root / 'candidate-subject.json')) == variant['projection_sha256']
    producer = guarded(P / 'typing-translations' / plan['translation_work'])
    require_closed(load(F / 'evidence' / plan['translation_run'] / 'receipt.json'),
                   load(F / 'evidence' / (plan['translation_run'] + '-source-after.json')), {0})
    subject = load(producer / 'subject.json')
    assert subject['source_mode'] == 'isolated_candidate_not_production'
    assert subject['variant'] == variant and subject['no_added_opacity_or_exclusion']
    assert load(producer / 'result.json')['exit_code'] == 0
    owner = subject['source_owner']
    assert read(producer / 'owner.rs') == read(root / owner['path'])
    closure = load(producer / 'body-closure.json')
    assert closure['complete'] and len(closure['methods']) == 1
    assert closure['methods'][0]['name'] == 'supported_scalar'
    assert sha(read(producer / 'owner.rs')) == closure['owner_sha256']
    assert sha(read(producer / 'behavior_core.llbc')) == closure['llbc_sha256'] == subject['llbc_sha256']
    extraction = guarded(P / 'typing-extractions' / variant['extraction_name'])
    require_closed(load(F / 'evidence' / variant['extraction_run'] / 'receipt.json'),
                   load(F / 'evidence' / (variant['extraction_run'] + '-source-after.json')), {0})
    assert read(extraction / 'behavior_core.llbc') == read(producer / 'behavior_core.llbc')
    fence_path = producer / 'generated-fence.json'
    generated_fence = load(fence_path)
    from wire_generated_identity import verify_generated_sources
    verify_generated_sources(producer / 'generated', generated_fence)
else:
    producer = guarded(P / 'typing-extractions/command058001')
    require_closed(load(F / 'evidence/command-scalar-extract001/receipt.json'),
                   load(F / 'evidence/command-scalar-extract001-source-after.json'), {0})
    subject, prior = load(producer / 'subject.json'), load(producer / 'result.json')
    assert subject['source_mode'] == 'production' and subject['projection'] is None
    assert prior['charon_succeeded'] and prior['aeneas_succeeded']
    closure = load(producer / 'body-closure.json')
    assert closure['complete'] and len(closure['methods']) == 1
    assert closure['methods'][0]['name'] == 'supported_scalar' and closure['methods'][0]['complete_actual_body']
    assert sha(read(producer / 'behavior_core.llbc')) == closure['llbc_sha256']
    owner = subject['config']['owner']
    assert sha(read(R / owner['path'])) == owner['sha256'] == sha(read(producer / 'types.rs'))
    require_closed(load(F / 'evidence/command-generated-fence001/receipt.json'),
                   load(F / 'evidence/command-generated-fence001-source-after.json'), {0})
    fence_path = F / 'evidence/command-generated-fence-001.json'
    generated_fence = load(fence_path)
    assert generated_fence['reproduction_equal'] and generated_fence['llbc_sha256'] == closure['llbc_sha256']
    from wire_generated_identity import verify_generated_sources
    verify_generated_sources(producer / 'generated', generated_fence)
config = tools()
backend = guarded(Path(load(F / 'inputs/tools.json')['backend']))
library = guarded(backend / '.lake/build/lib/lean')
canonical = guarded(P / 'typing-proofs/shape002/imports')
work = guarded(P / 'command-construction-proofs' / name)
work.mkdir(parents=True, mode=0o700, exist_ok=False)
project, compiled, imports = [guarded(work / part) for part in ['project', 'compiled', 'imports']]
for path in [project, compiled, imports]:
    path.mkdir()
entries = []


def import_library(root):
    for filename in sorted(os.listdir(root)):
        if filename in ['parameters.bin', 'compression_prover_key.bin']:
            continue
        source = guarded(root / filename)
        s = source.lstat()
        if stat.S_ISDIR(s.st_mode):
            import_library(source)
            continue
        assert stat.S_ISREG(s.st_mode)
        relative = str(source.relative_to(library))
        raw = read(source)
        retained = guarded(canonical / relative)
        rs = retained.lstat()
        assert stat.S_ISREG(rs.st_mode) and rs.st_uid == os.getuid()
        assert (rs.st_dev, rs.st_ino) != (s.st_dev, s.st_ino) and read(retained) == raw
        target = guarded(imports / relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        os.link(retained, target)
        entries.append(dict(path=relative, bytes=len(raw), sha256=sha(raw)))
        assert len(entries) <= 4096 and sum(x['bytes'] for x in entries) <= 256 * 1024**2


import_library(library)
rows = []
for module, source in [('BehaviorCore.TypesExternal', F / 'model/TypingPrimitives/TypesExternal.lean'),
                       ('BehaviorCore.Types', producer / 'generated/Types.lean'),
                       ('BehaviorCore.Funs', producer / 'generated/Funs.lean')] + [
        (module, F / 'model' / (module.replace('.', '/') + '.lean')) for module in plan['model_modules']]:
    raw = read(source)
    if module == 'Core038.CommandConstruction':
        text = raw.decode()
        changes = {
            'forget-name': ('claimed := if source.name ∈ state.claimed then state.claimed else state.claimed ++ [source.name]', 'claimed := state.claimed'),
            'drop-name-errors': ('problems := state.problems ++ nameProblems state source}', 'problems := state.problems}'),
            'allow-reference': ('if Core038.EntityConstruction.referenceWire source.wire then reject state (referenceProblem source)', 'if false then reject state (referenceProblem source)'),
            'skip-sort': ('let fields := sortedFields state.fields', 'let fields := state.fields'),
            'count-saturates': ('if value ≤ 2^32 - 1 then .ok (Core038.RegistryConstruction.be32 value) else .error ()', 'if value ≤ 2^32 - 1 then .ok (Core038.RegistryConstruction.be32 value) else .ok (Core038.RegistryConstruction.be32 value)'),
            'wrong-tag': ('pure (Core038.RegistryConstruction.taggedMessage "behavior.command_declaration.v1" body)', 'pure (Core038.RegistryConstruction.taggedMessage "behavior.module.v2" body)'),
            'drop-name-group': ('groups.globals ++ groups.constraints ++ groups.actions ++ groups.reads ++\n    commands.map', 'groups.globals ++ groups.constraints ++ groups.actions ++\n    commands.map'),
            'ignore-errors': ('if state.problems = [] then .ok state else .error state.problems', '.ok state'),
        }
        if case in changes:
            before, after = changes[case]
            assert text.count(before) == 1
            text = text.replace(before, after, 1)
        raw = text.encode()
    if module == 'Core038.CommandConstructionScalar':
        text = raw.decode()
        if case == 'benign':
            text += '\n-- Benign command scalar bridge source; independently recheck all expected roots.\n'
        if case in ['weak-root', 'axiom-root']:
            start = text.index('theorem native_payload_classification ')
            end = text.index('\nend Core038.CommandConstructionScalar', start)
            statement = text[start + len('theorem native_payload_classification'):text.index(' := by', start)]
            replacement = 'theorem native_payload_classification : True := by trivial\n'
            if case == 'axiom-root':
                replacement = 'axiom injectedWire' + statement + '\ntheorem native_payload_classification' + statement + ' := injectedWire native model related\n'
            text = text[:start] + replacement + text[end:]
        raw = text.encode()
    target = guarded(project / (module.replace('.', '/') + '.lean'))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(raw)
    rows.append(dict(module=module, bytes=len(raw), sha256=sha(raw)))
for source, target in [(Path(__file__), 'controller.py'),
                       (plan_path, 'plan.json')]:
    guarded(work / target).write_bytes(read(source))
context = dict(format='core036.declared-import-context.v2', root=str(imports), entries=entries)
guarded(work / 'subject.json').write_text(json.dumps(dict(mode=mode, case=case, sources=rows,
    source_owner=owner, translation_subject_sha256=sha(read(producer / 'subject.json')),
    generated_fence_sha256=sha(read(fence_path)),
    generated_bodies_unmodified=True, application_imports=context,
    native_correspondence='unestablished', whole_product_complete=False), indent=2) + '\n')
env = dict(os.environ)
env.update(config['environment'])
env.update(LEAN_PATH=os.pathsep.join(map(str, [compiled, imports, *dependency_library_paths(backend)])),
           LEAN_NUM_THREADS='1', MALLOC_ARENA_MAX='2')
env.pop('LD_PRELOAD', None)
if mode in ['proof', 'audit']:
    roots = load(F / 'inputs/command-construction-roots.json')
    guarded(work / 'roots.json').write_bytes(read(F / 'inputs/command-construction-roots.json'))
if mode == 'proof':
    from check_proofs import check_declared_proof_v2
    guarded(project / 'lakefile.toml').write_text('name = "core038_command_scalar"\nversion = "0.0.0"\n')
    result = check_declared_proof_v2(project=project, compiled=compiled, sdk=Path(config['sdk']),
        backend=backend, env=env, modules=[x['module'] for x in rows], roots=roots,
        expected_files={x['module']: x['sha256'] for x in rows}, out=guarded(work / 'check'),
        kernel_mode='selected-root-literal-replay-v2', imported_context=context)
    print(json.dumps(dict(status=result['status'], roots=len(roots), whole_product_complete=False)))
    raise SystemExit(0)
if mode == 'audit':
    from check_proofs import theorem_audit_source_v2
    guarded(project / 'Audit.lean').write_text(theorem_audit_source_v2('Core038.CommandConstructionScalar', roots))
    rows.append(dict(module='Audit'))
for row in rows:
    module = row['module']
    output = guarded(compiled / (module.replace('.', '/') + '.olean'))
    output.parent.mkdir(parents=True, exist_ok=True)
    argv = [str(Path(config['sdk']) / 'bin/lean'), '-j1', '-s131072', '-M4096', '-R', str(project),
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
