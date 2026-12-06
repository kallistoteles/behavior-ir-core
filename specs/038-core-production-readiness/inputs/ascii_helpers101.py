"""Compile unchanged generated099 helpers against explicit read models; no source-proof claim."""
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
G = P / 'typing-extractions/ascii099leafreplay001'
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, GateRunner37, allocation_check
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from phase_profile_logic import require_closed
from admission_native081 import checked_file
from admission_batch082 import run_guarded
from native_command082 import capture
from retention_io068 import sync_retained
from ascii_strings_green100 import library

sha = lambda b: hashlib.sha256(b).hexdigest()
NAMES = ['ascii_helpers101.py', 'AsciiHelpers101Tests.lean', 'ascii-helpers101-tests.json',
         'ascii_strings_green100.py', 'native_command082.py', 'admission_native081.py',
         'admission_batch082.py', 'retention_io068.py']
ATTEMPTS = {'red': '003', 'green': '013'}
CASES = 30


def forecast():
    a = select_allocation(F, 'phase74')
    allocation_check(a)
    p, d = select_profile(F, 'core-work10g5-data3808')
    g = GateRunner37(profile_path=p, expected_sha=d, allocation_path=a)
    g.control_paths = (F,)
    usage, free = observe(g)
    growth = dict(cache_growth=8 * 1024**2, temporary_growth=1024**2,
                  evidence_growth=192 * 1024, data_growth=192 * 1024)
    admit(g.limits, usage, free, **growth)
    return dict(usage=usage, free=free, projection=growth)


def producer():
    n = 'ascii099-leaf-replay001'
    receipt = read(E / n / 'receipt.json')
    after = read(E / (n + '-source-after.json'))
    require_closed(json.loads(receipt), json.loads(after), {0})
    stdout = read(E / n / 'stdout.txt')
    assert sha(stdout) == json.loads(receipt)['stdout_sha256']
    result = read(G / 'result.json')
    assert json.loads(result) == json.loads(stdout)
    manifest = read(G / 'generated-manifest.json')
    assert sha(manifest) == json.loads(result)['generated_manifest']['sha256']
    rows = json.loads(manifest)['entries']
    assert len(rows) == 5
    for row in rows:
        b = read(G / 'generated' / row['path'])
        assert (len(b), sha(b)) == (row['bytes'], row['sha256'])
    return dict(receipt_sha256=sha(receipt), after_sha256=sha(after),
                result_sha256=sha(result), manifest_sha256=sha(manifest))


def red_external():
    text = read(G / 'generated/FunsExternal_Template.lean').decode()
    # Each complete template signature gets an explicitly unsupported RED body.
    # All seventeen declarations are functions returning Result.
    hits = re.findall(r'(?ms)^axiom\s+(.+?)(?=\n/--|\Z)', text)
    assert len(hits) == 17
    for body in hits:
        text = text.replace('axiom\n  ' + body, 'def\n  ' + body + '\n  := by intros; exact fail .undef') if 'axiom\n  ' + body in text else text.replace('axiom ' + body, 'def ' + body + '\n  := by intros; exact fail .undef')
    assert not re.search(r'(?m)^axiom\b', text)
    return text.encode()


def red_producer():
    n = 'ascii-helpers101-red' + ATTEMPTS['red']
    receipt = read(E / n / 'receipt.json')
    after = read(E / (n + '-source-after.json'))
    require_closed(json.loads(receipt), json.loads(after), {0})
    stdout = read(E / n / 'stdout.txt')
    assert sha(stdout) == json.loads(receipt)['stdout_sha256']
    result = read(P / n / 'result.json')
    assert json.loads(result) == json.loads(stdout)
    assert json.loads(result)['status'] == 'frozen_helper_expectations_reject_red_stubs'
    assert json.loads(result)['cases'] == CASES and json.loads(result)['tests_exit'] == 1
    plan = read(P / n / 'plan.json')
    binding = json.loads(read(F / ('inputs/' + n + '-binding.json')))
    assert sha(plan) == binding['plan_sha256']
    frozen = json.loads(plan)['source_hashes']
    for name in ['AsciiHelpers101Tests.lean', 'ascii-helpers101-tests.json']:
        assert sha(read(F / 'inputs' / name)) == sha(read(P / n / name)) == frozen[name]
    return dict(receipt_sha256=sha(receipt), after_sha256=sha(after),
                stdout_sha256=sha(stdout), result_sha256=sha(result),
                plan_sha256=sha(plan), frozen_tests={name: frozen[name] for name in
                    ['AsciiHelpers101Tests.lean', 'ascii-helpers101-tests.json']})


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in {'prepare', 'run'} or sys.argv[2] not in {'red', 'green'}:
        raise ValueError('AsciiHelpers101Mode')
    mode, variant = sys.argv[1:]
    name = 'ascii-helpers101-' + variant + ATTEMPTS[variant]
    w = P / name
    binding = F / ('inputs/' + name + '-binding.json')
    names = NAMES + (['AsciiHelpers101External.lean', 'AsciiHelpers101Proofs.lean', 'AsciiHelpers101Support.lean'] if variant == 'green' else [])
    if mode == 'prepare':
        assert not guarded(P / 'active-tree.json').exists()
        guarded(w).mkdir(mode=0o700, exist_ok=False)
        for n in names:
            guarded(w / n).write_bytes(read(F / 'inputs' / n))
        hashes = {n: sha(read(w / n)) for n in names}
        guarded(w / 'source-before.json').write_text(json.dumps(hashes) + '\n')
        sync_retained([*[w / n for n in names], w / 'source-before.json'], [w, P])
        if variant == 'red':
            assert not guarded(F / 'inputs/AsciiHelpers101External.lean').exists()
            red = None
        else:
            red = red_producer()
        before = forecast()
        origin = producer()
        context, lib = library()
        tests = json.loads(read(w / 'ascii-helpers101-tests.json'))
        assert sha(read(w / 'AsciiHelpers101Tests.lean')) == tests['source_sha256']
        assert len(tests['roots']) == CASES and len(tests['expected_rfl_lines']) == CASES
        for sub in ['project/BehaviorCore', 'compiled/BehaviorCore']:
            guarded(w / sub).mkdir(mode=0o700, parents=True)
        for n in ['Types', 'Funs']:
            guarded(w / ('project/BehaviorCore/' + n + '.lean')).write_bytes(read(G / ('generated/' + n + '.lean')))
        ext = red_external() if variant == 'red' else read(w / 'AsciiHelpers101External.lean')
        guarded(w / 'project/BehaviorCore/FunsExternal.lean').write_bytes(ext)
        if variant == 'green':
            proof = read(w / 'AsciiHelpers101Proofs.lean')
            guarded(w / 'project/AsciiHelpers101Support.lean').write_bytes(read(w / 'AsciiHelpers101Support.lean'))
            statement_proof = proof.replace(b'public import AsciiHelpers101Support\n', b'', 1)
            assert proof.count(b'public import AsciiHelpers101Support\n') == 1
            tests_source = read(w / 'AsciiHelpers101Tests.lean')
            # Only proof blocks may differ: the complete statement/scaffold bytes
            # remain the frozen RED input. No new or changed expectation is accepted.
            proof_parts = statement_proof.split(b' := by\n')
            tests_parts = tests_source.split(b' := by\n')
            assert len(proof_parts) == len(tests_parts) == CASES + 1
            assert proof_parts[0] == tests_parts[0]
            for index in range(1, CASES + 1):
                red_body, red_rest = tests_parts[index].split(b'\n\n', 1)
                green_body, green_rest = proof_parts[index].split(b'\n\n', 1)
                assert red_body == b'  rfl' and green_body.startswith((b'  simp [', b'  simp_all [', b'  have '))
                assert red_rest == green_rest
            project_tests = proof
        else:
            project_tests = read(w / 'AsciiHelpers101Tests.lean')
        guarded(w / 'project/AsciiHelpers101Tests.lean').write_bytes(project_tests)
        plan = dict(source_hashes=hashes, variant=variant, producer=origin, library=lib, red_producer=red,
                    tools_sha256=sha(read(F / 'inputs/tools.json')),
                    project_sources={str(p.relative_to(w / 'project')): checked_file(p)
                        for p in (w / 'project').glob('**/*.lean')},
                    preflight=before, scope='Actual unedited generated099 helper/closure definitions compile with explicit external models. Frozen finite conformance controls only; no universal or native source correspondence, unsupported dict slots or whole Core acceptance.',
                    whole_product_complete=False)
        guarded(w / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
        guarded(binding).write_text(json.dumps(dict(plan_sha256=sha(read(w / 'plan.json')))) + '\n')
        sync_retained([w / 'plan.json', binding, *[w / 'project' / n for n in plan['project_sources']]], [w, w / 'project', w / 'project/BehaviorCore', binding.parent])
        print(json.dumps(dict(prepared=True, variant=variant, plan_sha256=sha(read(w / 'plan.json')), preflight=before)))
        return
    plan = json.loads(read(w / 'plan.json'))
    b = json.loads(read(binding))

    def sources():
        assert sha(read(w / 'plan.json')) == b['plan_sha256']
        for n, digest in plan['source_hashes'].items():
            assert sha(read(F / 'inputs' / n)) == sha(read(w / n)) == digest
        if variant == 'red':
            assert not guarded(F / 'inputs/AsciiHelpers101External.lean').exists()
        else:
            assert red_producer() == plan['red_producer']
        assert producer() == plan['producer']
        assert library()[1] == plan['library']
        assert sha(read(F / 'inputs/tools.json')) == plan['tools_sha256']
        for n, ref in plan['project_sources'].items():
            assert checked_file(w / 'project' / n) == ref

    def action():
        from model_gate import tools
        from nonpos_lean_probe_v2 import dependency_library_paths
        config = tools()
        sdk = Path(config['sdk'])
        backend = Path(json.loads(read(F / 'inputs/tools.json'))['backend'])
        env = {**os.environ, **config['environment'],
               'LEAN_PATH': os.pathsep.join(map(str, [w / 'compiled', L / 'compiled', *dependency_library_paths(backend)])),
               'LEAN_NUM_THREADS': '1', 'MALLOC_ARENA_MAX': '2', 'TMPDIR': str(P / 'tmp')}
        env.pop('LD_PRELOAD', None)
        before = forecast()
        commands = []
        for n in ['BehaviorCore/Types', 'BehaviorCore/FunsExternal', 'BehaviorCore/Funs'] + (['AsciiHelpers101Support'] if variant == 'green' else []):
            argv = [str(sdk / 'bin/lean'), '-j1', '-s131072', '-M4096', '-R', str(w / 'project'),
                    '-o', str(w / ('compiled/' + n + '.olean')), str(w / ('project/' + n + '.lean'))]
            code, out, err = capture(w, n.replace('/', '-') , argv, env, expected={0}, timeout=180, max_bytes=1024**2, file_limit_bytes=8*1024**2)
            assert out == err == b''
            commands.append(checked_file(w / (n.replace('/', '-') + '.command.json')))
        code, out, err = capture(w, 'tests', [str(sdk / 'bin/lean'), '-j1', '-s131072', '-M4096', '-R', str(w / 'project'),
               str(w / 'project/AsciiHelpers101Tests.lean')], env, expected={1 if variant == 'red' else 0}, timeout=180, max_bytes=1024**2, file_limit_bytes=8*1024**2)
        assert err == b''
        if variant == 'red':
            tests = json.loads(read(w / 'ascii-helpers101-tests.json'))
            errors = [l for l in out.decode().splitlines() if ': error:' in l]
            matches = [re.fullmatch(re.escape(str(w / 'project/AsciiHelpers101Tests.lean')) + r':(\d+):\d+: error: Tactic `rfl` failed:.*', l) for l in errors]
            assert len(errors) == len(tests['roots']) and all(matches)
            assert [int(m[1]) for m in matches] == tests['expected_rfl_lines']
            status = 'frozen_helper_expectations_reject_red_stubs'
        else:
            assert out == b''
            status = 'actual_generated_helpers_pass_frozen_conformance'
        result = dict(status=status, generated_modules_compile=True, tests_exit=code, cases=CASES,
                      commands=commands+[checked_file(w / 'tests.command.json')],
                      preflight=before, scope=plan['scope'], whole_product_complete=False)
        guarded(w / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
        sync_retained([w / 'result.json'], [w])
        print(json.dumps(result))
    run_guarded(sources, action)


if __name__ == '__main__':
    main()
