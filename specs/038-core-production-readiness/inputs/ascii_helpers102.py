"""Frozen universal equations for unchanged generated099 helpers and read models101."""
import hashlib
import json
import os
import re
import sys
from pathlib import Path
R = Path('/data/repos/behavior-ir-core-033')
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
L = P / 'library097-abi002'
H = P / 'ascii-helpers101-green013'
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, allocation_check, GateRunner37
from run import select_allocation, select_profile
from guarded_storage079 import observe, admit
from phase_profile_logic import require_closed
from admission_native081 import checked_file
from admission_batch082 import run_guarded
from ascii_helpers101 import producer
from ascii_strings_green100 import library
from native_command082 import capture
from retention_io068 import sync_retained
sha = lambda b: hashlib.sha256(b).hexdigest()
ATTEMPTS = {'red': '003', 'green': '005', 'proof': '002'}
MODULES = ['BehaviorCore.Types', 'BehaviorCore.FunsExternal', 'BehaviorCore.Funs',
           'AsciiHelpers101Support', 'AsciiHelpers102']
NAMES = ['ascii_helpers102.py', 'AsciiHelpers102Red.lean', 'ascii-helpers102-roots.json',
         'ascii-helpers102-audit-roots001.json',
         'ascii_helpers101.py', 'ascii_strings_green100.py', 'AsciiHelpers101External.lean',
         'AsciiHelpers101Support.lean', 'reused_proofs091.py', 'replay_tool091.py',
         'native_command082.py', 'admission_native081.py', 'admission_batch082.py',
         'retention_io068.py']


def same_statements(frozen, proof):
    extra = b'public import AsciiHelpers101Support\n'
    if proof.count(extra) != 1:
        raise ValueError('Helper102SupportImport')
    stripped = proof.replace(extra, b'', 1)
    red = re.split(br'(?m)^theorem ', frozen)
    green = re.split(br'(?m)^theorem ', stripped)
    if len(red) != 5 or len(green) != 5 or red[0] != green[0]:
        raise ValueError('Helper102StatementCountOrPrefix')
    for r, g in zip(red[1:], green[1:], strict=True):
        rs, rb = r.split(b' := by\n', 1)
        gs, gb = g.split(b' := by\n', 1)
        if rs != gs or not rb.startswith(b'  rfl'):
            raise ValueError('Helper102StatementChanged')
        suffix = rb[len(b'  rfl'):]
        if not suffix or not gb.endswith(suffix) or not gb[:-len(suffix)].strip():
            raise ValueError('Helper102ScaffoldChanged')


def audit_catalog(w):
    base = json.loads(read(w/'ascii-helpers102-roots.json'))
    corrected = json.loads(read(w/'ascii-helpers102-audit-roots001.json'))
    row = next(r for r in base['roots'] if r['id'] == 'position_exact')
    old = 'Aeneas.Std.core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position'
    new = '_root_.core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position'
    if row['expected_type'].count(old) != 1:
        raise ValueError('Helper102OriginalAuditReference')
    row['expected_type'] = row['expected_type'].replace(old, new, 1)
    if corrected != base:
        raise ValueError('Helper102AuditReferenceOnly')
    return corrected


def forecast(variant):
    a = select_allocation(F, 'phase75')
    allocation_check(a)
    p, d = select_profile(F, 'core-work10g5-data3808')
    g = GateRunner37(profile_path=p, expected_sha=d, allocation_path=a)
    g.control_paths = (F,)
    u, f = observe(g)
    growth = dict(cache_growth=(48 if variant == 'proof' else 8)*1024**2,
                  temporary_growth=1024**2, evidence_growth=192*1024, data_growth=192*1024)
    admit(g.limits, u, f, **growth)
    return dict(usage=u, free=f, projection=growth)


def helper_context():
    n = H.name
    receipt = read(E/n/'receipt.json')
    after = read(E/(n+'-source-after.json'))
    require_closed(json.loads(receipt), json.loads(after), {0})
    out = read(E/n/'stdout.txt')
    assert sha(out) == json.loads(receipt)['stdout_sha256']
    result = read(H/'result.json')
    assert json.loads(out) == json.loads(result)
    assert sha(result) == '63887a9a0924fbe5fca37863130a502c826df70c10ec516c9af0291ad4040abd'
    plan = json.loads(read(H/'plan.json'))
    assert plan['producer'] == producer()
    for source, ref in plan['project_sources'].items():
        assert checked_file(H/'project'/source) == ref
    for name in ['AsciiHelpers101External.lean', 'AsciiHelpers101Support.lean']:
        assert sha(read(F/'inputs'/name)) == plan['source_hashes'][name]
    return dict(receipt_sha256=sha(receipt), after_sha256=sha(after), result_sha256=sha(result),
                generated_producer=producer(), plan_sha256=sha(read(H/'plan.json')))


def red_authority():
    n = 'ascii-helpers102-red' + ATTEMPTS['red']
    receipt = read(E/n/'receipt.json')
    after = read(E/(n+'-source-after.json'))
    require_closed(json.loads(receipt), json.loads(after), {0})
    out = read(E/n/'stdout.txt')
    assert sha(out) == json.loads(receipt)['stdout_sha256']
    result = read(P/n/'result.json')
    assert json.loads(out) == json.loads(result)
    assert json.loads(result)['status'] == 'four_universal_expected_equations_reject_rfl'
    assert json.loads(result)['proof_exit'] == 1
    plan = read(P/n/'plan.json')
    assert sha(plan) == json.loads(read(F/('inputs/'+n+'-binding.json')))['plan_sha256']
    for name in ['AsciiHelpers102Red.lean', 'ascii-helpers102-roots.json']:
        assert sha(read(F/'inputs'/name)) == json.loads(plan)['source_hashes'][name]
    return dict(receipt_sha256=sha(receipt), after_sha256=sha(after), result_sha256=sha(result),
                plan_sha256=sha(plan))


def main():
    assert len(sys.argv) == 3 and sys.argv[1] in {'prepare', 'run'} and sys.argv[2] in ATTEMPTS
    mode, variant = sys.argv[1:]
    w = P/('ascii-helpers102-'+variant+ATTEMPTS[variant])
    binding = F/('inputs/'+w.name+'-binding.json')
    names = NAMES + ([] if variant == 'red' else ['AsciiHelpers102.lean'])
    if mode == 'prepare':
        assert not guarded(P/'active-tree.json').exists()
        guarded(w).mkdir(mode=0o700, exist_ok=False)
        for n in names:
            guarded(w/n).write_bytes(read(F/'inputs'/n))
        hashes = {n: sha(read(w/n)) for n in names}
        guarded(w/'source-before.json').write_text(json.dumps(hashes)+'\n')
        sync_retained([*[w/n for n in names], w/'source-before.json'], [w, P])
        if variant == 'red':
            assert not guarded(F/'inputs/AsciiHelpers102.lean').exists()
        red = None if variant == 'red' else red_authority()
        before = forecast(variant)
        helper = helper_context()
        context, lib = library()
        rows = list(context['entries'])
        for sub in ['project', 'compiled', 'imports']:
            guarded(w/sub).mkdir(mode=0o700)
        for row in rows:
            origin = L/'compiled'/row['path']
            target = guarded(w/'imports'/row['path'])
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            os.link(guarded(origin), target)
        source = read(w/('AsciiHelpers102Red.lean' if variant == 'red' else 'AsciiHelpers102.lean'))
        frozen = read(w/'AsciiHelpers102Red.lean')
        if variant != 'red':
            same_statements(frozen, source)
        guarded(w/'project/AsciiHelpers102.lean').write_bytes(source)
        for module in MODULES[:-1]:
            name = module.replace('.', '/')+'.lean'
            target = guarded(w/'project'/name)
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            target.write_bytes(read(H/'project'/name))
        catalog = json.loads(read(w/'ascii-helpers102-roots.json'))
        assert len(catalog['roots']) == 4 and catalog['red_source_sha256'] == sha(frozen)
        audit_catalog(w)
        plan = dict(source_hashes=hashes, variant=variant, helper=helper, library=lib,
                    red_producer=red, tools_sha256=sha(read(F/'inputs/tools.json')),
                    imported_context=dict(context, root=str(w/'imports'), entries=rows),
                    project_sources={m: checked_file(w/'project'/(m.replace('.', '/')+'.lean')) for m in MODULES},
                    project_source_sha256=sha(source), preflight=before,
                    scope='Four frozen universal equations over the unchanged generated099 helpers and explicit read models101, including first-match, relative index, iterator consumption, checked usize arithmetic and slicing failures. Native valid UTF8/borrow/library adequacy and whole Core composition remain separate open obligations.',
                    whole_product_complete=False)
        guarded(w/'plan.json').write_text(json.dumps(plan, indent=2)+'\n')
        guarded(binding).write_text(json.dumps(dict(plan_sha256=sha(read(w/'plan.json'))))+'\n')
        sync_retained([w/'plan.json', binding, w/'project/AsciiHelpers102.lean'], [w, w/'project', binding.parent])
        print(json.dumps(dict(prepared=True, variant=variant, preflight=before)))
        return
    plan = json.loads(read(w/'plan.json'))
    def sources():
        assert sha(read(w/'plan.json')) == json.loads(read(binding))['plan_sha256']
        for n, digest in plan['source_hashes'].items():
            assert sha(read(w/n)) == sha(read(F/'inputs'/n)) == digest
        assert helper_context() == plan['helper'] and library()[1] == plan['library']
        if variant != 'red':
            assert red_authority() == plan['red_producer']
        assert sha(read(F/'inputs/tools.json')) == plan['tools_sha256']
        assert sha(read(w/'project/AsciiHelpers102.lean')) == plan['project_source_sha256']
        for module, ref in plan['project_sources'].items():
            assert checked_file(w/'project'/(module.replace('.', '/')+'.lean')) == ref
        for row in plan['imported_context']['entries']:
            b = read(w/'imports'/row['path'])
            assert (len(b), sha(b)) == (row['bytes'], row['sha256'])
    def action():
        from model_gate import tools
        from nonpos_lean_probe_v2 import dependency_library_paths
        config = tools()
        sdk = Path(config['sdk'])
        backend = Path(json.loads(read(F/'inputs/tools.json'))['backend'])
        env = {**os.environ, **config['environment'], 'LEAN_NUM_THREADS': '1',
               'MALLOC_ARENA_MAX': '2', 'TMPDIR': str(P/'tmp'),
               'LEAN_PATH': os.pathsep.join(map(str, [w/'compiled', w/'imports', *dependency_library_paths(backend)]))}
        env.pop('LD_PRELOAD', None)
        before = forecast(variant)
        if variant == 'proof':
            from reused_proofs091 import check_declared_proof_reused091
            proof = check_declared_proof_reused091(project=w/'project', compiled=w/'compiled', sdk=sdk,
                backend=backend, env=env, modules=MODULES,
                roots=audit_catalog(w)['roots'],
                expected_files={m: r['sha256'] for m, r in plan['project_sources'].items()}, out=w/'check',
                kernel_mode='selected-root-literal-replay-v2', imported_context=plan['imported_context'],
                replay_tool=json.loads(read(P/'stdmap091-proof-reused001/replay-tool.json')))
            result = dict(status='four_universal_helper_equations_fresh_kernel_checked', proof=proof)
        else:
            commands = []
            for module in MODULES[:-1]:
                name = module.replace('.', '/')
                destination = guarded(w/'compiled'/(name+'.olean'))
                destination.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                code, out, err = capture(w, name.replace('/', '-'), [str(sdk/'bin/lean'),
                    '-j1', '-s131072', '-M4096', '-R', str(w/'project'), '-o', str(destination),
                    str(w/'project'/(name+'.lean'))], env, expected={0}, timeout=180,
                    max_bytes=1024**2, file_limit_bytes=8*1024**2)
                assert out == err == b''
                commands.append(checked_file(w/(name.replace('/', '-')+'.command.json')))
            code, out, err = capture(w, 'equations', [str(sdk/'bin/lean'), '-j1', '-s131072', '-M4096',
                '-R', str(w/'project'), str(w/'project/AsciiHelpers102.lean')], env,
                expected={1 if variant == 'red' else 0}, timeout=180, max_bytes=1024**2, file_limit_bytes=8*1024**2)
            assert err == b''
            if variant == 'red':
                catalog = json.loads(read(w/'ascii-helpers102-roots.json'))
                errors = [l for l in out.decode().splitlines() if ': error:' in l]
                matches = [re.fullmatch(re.escape(str(w/'project/AsciiHelpers102.lean'))+r':(\d+):\d+: error: Tactic `rfl` failed:.*', l) for l in errors]
                assert len(errors) == 4 and all(matches)
                assert [int(m[1]) for m in matches] == catalog['expected_rfl_lines']
            else:
                assert out == b''
            result = dict(status='four_universal_expected_equations_reject_rfl' if variant == 'red' else
                          'four_universal_helper_equations_compile', proof_exit=code,
                          commands=commands+[checked_file(w/'equations.command.json')])
        result.update(preflight=before, scope=plan['scope'], whole_product_complete=False)
        guarded(w/'result.json').write_text(json.dumps(result, indent=2)+'\n')
        sync_retained([w/'result.json'], [w])
        if variant == 'proof':
            print(json.dumps(dict(status=result['status'], roots=4,
                result_sha256=sha(read(w/'result.json')), whole_product_complete=False)))
        else:
            print(json.dumps(result))
    run_guarded(sources, action)


if __name__ == '__main__':
    main()
