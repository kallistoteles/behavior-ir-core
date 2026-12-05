"""Rebuild the complete compiler-discovered consumer closure of Iterator."""
import hashlib
import json
import os
import sys
from pathlib import Path

R = Path('/data/repos/behavior-ir-core-033')
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
D = P / 'library093-dependencies001'
W = P / 'library093-build002'
OLD = P / 'stdlib092-model-red003'
GREEN = P / 'stdlib092-model-green009'
NAMES = ['library_build093.py', 'library_dependencies093.py', 'library_rebuild093.py',
         'test_library_rebuild093.py', 'native_command082.py', 'admission_batch082.py',
         'admission_native081.py']
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, GateRunner37, allocation_check
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from source_manifest import verify
from phase_profile_logic import require_closed
from retention_io068 import sync_retained
from admission_batch082 import run_guarded
from native_command082 import capture
from library_rebuild093 import rebuild_order

sha = lambda raw: hashlib.sha256(raw).hexdigest()
RUNTIME = ['.ilean', '.ir', '.ir.sig', '.olean', '.olean.private', '.olean.server']


def main():
    mode = sys.argv[1]
    if mode == 'prepare':
        assert not guarded(P / 'active-tree.json').exists()
        guarded(W).mkdir(mode=0o700, exist_ok=False)
        for name in NAMES:
            guarded(W / name).write_bytes(read(F / 'inputs' / name))
        guarded(W / 'source-before.json').write_text(json.dumps({
            name: sha(read(W / name)) for name in NAMES}) + '\n')
        sync_retained([W / name for name in NAMES] + [W / 'source-before.json'], [W])
        allocation = select_allocation(F, 'phase64')
        allocation_check(allocation)
        profile, digest = select_profile(F, 'data-reserve3824')
        gate = GateRunner37(profile_path=profile, expected_sha=digest, allocation_path=allocation)
        gate.control_paths = (F,)
        usage, free = observe(gate)
        growth = dict(cache_growth=64 * 1024**2, temporary_growth=8 * 1024**2,
                      evidence_growth=384 * 1024, data_growth=384 * 1024)
        admit(gate.limits, usage, free, **growth)
        require_closed(json.loads(read(E / 'library093-dependencies001/receipt.json')),
                       json.loads(read(E / 'library093-dependencies001-source-after.json')), {0})
        dependency = json.loads(read(D / 'dependencies.json'))
        order = rebuild_order(dependency['graph'], {'Aeneas.Std.Core.Iter'})
        assert order == dependency['rebuild_order'] and len(order) == 52
        prior = json.loads(read(D / 'plan.json'))
        for name, digest in prior['source_hashes'].items():
            assert sha(read(D / name)) == sha(read(F / 'inputs' / name)) == digest
        for row in prior['sources']:
            raw = read(D / 'project' / row['relative'])
            assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
            target = guarded(W / 'project' / row['relative'])
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            if row['module'] == 'Aeneas.Std.Core.Iter':
                candidate = read(GREEN / 'project' / row['relative'])
                assert sha(candidate) == prior['candidate_source_sha256']
                target.write_bytes(candidate)
            else:
                os.link(guarded(D / 'project' / row['relative']), target)
        original_raw = read(GREEN / 'library-manifest.json')
        assert sha(original_raw) == prior['library_manifest_sha256']
        original = json.loads(original_raw)
        guarded(W / 'original-library-manifest.json').write_bytes(original_raw)
        affected = {name.replace('.', '/') for name in order}
        unaffected = []
        for row in original['entries']:
            if any(row['path'].startswith(name + '.') for name in affected):
                continue
            source = guarded(OLD / 'imports' / row['path'])
            raw = read(source)
            assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
            target = guarded(W / 'compiled' / row['path'])
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            os.link(source, target)
            unaffected.append(row)
        consumer = read(D / 'project/LibraryConsumer093.lean')
        assert sha(consumer) == prior['consumer_sha256']
        guarded(W / 'project/LibraryConsumer093.lean').write_bytes(consumer)
        assert consumer.count(b'  it.map callback iter f\n') == 1
        guarded(W / 'mutant').mkdir(mode=0o700)
        guarded(W / 'mutant/LibraryConsumer093.lean').write_bytes(consumer.replace(
            b'  it.map callback iter f\n',
            b'  core.iter.traits.iterator.Iterator.map.default iter f\n'))
        registry = b'module\npublic import Aeneas\npublic import Aeneas.Extract.Extract\nrun_meta Aeneas.Extract.print\n'
        guarded(W / 'project/Registry093.lean').write_bytes(registry)
        for directory in ['registry-before', 'registry-after', 'consumer', 'mutant-compiled']:
            guarded(W / directory).mkdir(mode=0o700)
        quality = json.loads(read(E / 'current-native-quality-022.json'))
        verify(R, E, quality['files_manifest'])
        frozen = {str(path.relative_to(W)): sha(read(path)) for path in [
            W / 'project/LibraryConsumer093.lean', W / 'mutant/LibraryConsumer093.lean',
            W / 'project/Registry093.lean']}
        frozen.update({str(Path('project') / row['relative']):
                       sha(read(W / 'project' / row['relative'])) for row in prior['sources']})
        plan = dict(source_hashes={name: sha(read(W / name)) for name in NAMES},
                    frozen_hashes=frozen, dependency_sha256=sha(read(D / 'dependencies.json')),
                    dependency_plan_sha256=sha(read(D / 'plan.json')), rebuild_order=order,
                    original_manifest_sha256=sha(original_raw),
                    unaffected=unaffected, native_baseline=quality['files_manifest'],
                    preflight=dict(usage=usage, free=free, projection=growth),
                    scope='Private compatible 52-module consumer-closure rebuild, complete registry delta and three Type0 consumer equations checked by Lean compilation. No independent selected-root replay in this new context, native Rust correspondence, new Aeneas executable or production acceptance.',
                    forecast_limit='Forecast informed by48,800,445 prior artifact bytes; it is not an aggregate per-command output ceiling. Original supervised role/per-run caps remain enforced.',
                    whole_product_complete=False)
        guarded(W / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
        guarded(F / 'inputs/library-build093-binding002.json').write_text(
            json.dumps(dict(plan_sha256=sha(read(W / 'plan.json')))) + '\n')
        sync_retained([W / 'plan.json'], [W])
        print(json.dumps(dict(prepared=True, affected_modules=len(order),
                              prior_artifact_bytes=dependency['selected_old_artifact_bytes'])))
        return
    if mode != 'run':
        raise ValueError('LibraryBuildMode')
    binding = json.loads(read(F / 'inputs/library-build093-binding002.json'))
    assert sha(read(W / 'plan.json')) == binding['plan_sha256']
    plan = json.loads(read(W / 'plan.json'))
    from model_gate import tools
    from nonpos_lean_probe_v2 import dependency_library_paths
    config = tools()
    sdk = Path(config['sdk'])
    backend = Path(json.loads(read(F / 'inputs/tools.json'))['backend'])
    external = dependency_library_paths(backend)

    def environment(prefix):
        env = {**os.environ, **config['environment'],
               'LEAN_PATH': os.pathsep.join(map(str, [prefix, *external])),
               'LEAN_NUM_THREADS': '1', 'MALLOC_ARENA_MAX': '2', 'TMPDIR': str(P / 'tmp')}
        env.pop('LD_PRELOAD', None)
        return env

    argv = [str(sdk / 'bin/lean'), '-j1', '-s131072', '-M4096', '-R', str(W / 'project')]

    def sources():
        assert sha(read(W / 'plan.json')) == binding['plan_sha256']
        assert sha(read(D / 'dependencies.json')) == plan['dependency_sha256']
        assert sha(read(D / 'plan.json')) == plan['dependency_plan_sha256']
        for name, digest in plan['source_hashes'].items():
            assert sha(read(W / name)) == sha(read(F / 'inputs' / name)) == digest
        for name, digest in plan['frozen_hashes'].items():
            assert sha(read(W / name)) == digest
        original_raw = read(W / 'original-library-manifest.json')
        assert sha(original_raw) == plan['original_manifest_sha256']
        assert sha(read(GREEN / 'library-manifest.json')) == plan['original_manifest_sha256']
        for row in json.loads(original_raw)['entries']:
            raw = read(OLD / 'imports' / row['path'])
            assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
        for row in plan['unaffected']:
            raw = read(W / 'compiled' / row['path'])
            assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
        verify(R, E, plan['native_baseline'])

    def command(label, args, prefix, expected={0}, timeout=300):
        return capture(W, label, args, environment(prefix), expected=expected, timeout=timeout,
                       max_bytes=16 * 1024**2, file_limit_bytes=16 * 1024**2)

    def action():
        result = dict(scope=plan['scope'], whole_product_complete=False, completed_modules=[])
        try:
            fresh = []
            for ordinal, name in enumerate(plan['rebuild_order']):
                relative = name.replace('.', '/')
                output = guarded(W / 'compiled' / (relative + '.olean'))
                output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                assert all(not guarded(W / 'compiled' / (relative + suffix)).exists()
                           for suffix in RUNTIME)
                command('module-' + str(ordinal).zfill(3), [*argv, '-o', str(output),
                    '-i', str(W / 'compiled' / (relative + '.ilean')),
                    str(W / 'project' / (relative + '.lean'))], W / 'compiled')
                for suffix in RUNTIME:
                    path = guarded(W / 'compiled' / (relative + suffix))
                    raw = read(path)
                    fresh.append(dict(path=relative + suffix, bytes=len(raw), sha256=sha(raw)))
                result['completed_modules'].append(name)
                guarded(W / 'progress.json').write_text(json.dumps(result) + '\n')
            command('consumer', [*argv, '-o', str(W / 'consumer/LibraryConsumer093.olean'),
                    str(W / 'project/LibraryConsumer093.lean')], W / 'compiled')
            code, out, err = command('wrong-dispatch', [str(sdk / 'bin/lean'), '-j1',
                '-s131072', '-M4096', '-R', str(W / 'mutant'), '-o',
                str(W / 'mutant-compiled/LibraryConsumer093.olean'),
                str(W / 'mutant/LibraryConsumer093.lean')], W / 'compiled', expected={1})
            assert b'rfl' in out + err and b'fail Error.panic' in out + err
            command('registry-before', [*argv, '-o', str(W / 'registry-before/Registry093.olean'),
                    str(W / 'project/Registry093.lean')], OLD / 'imports')
            command('registry-after', [*argv, '-o', str(W / 'registry-after/Registry093.olean'),
                    str(W / 'project/Registry093.lean')], W / 'compiled')
            def lines(raw):
                return {line.strip() for line in raw.decode().splitlines()
                        if line.strip() and not line.lstrip().startswith('(*')}
            before = lines(read(W / 'registry-before.stdout.txt'))
            after = lines(read(W / 'registry-after.stdout.txt'))
            removed, added = before - after, after - before
            assert len(removed) == 1 and len(added) == 2
            assert all('Iterator' in line for line in [*removed, *added])
            assert any('("map", "map")' in line for line in added)
            assert any('core::iter::traits::iterator::Iterator::map' in line for line in added)
            context = dict(format='core036.declared-import-context.v2', root=str(W / 'compiled'),
                           entries=sorted([*plan['unaffected'], *fresh], key=lambda row: row['path']))
            assert len({row['path'] for row in context['entries']}) == len(context['entries'])
            guarded(W / 'library-manifest.json').write_text(json.dumps(context, indent=2) + '\n')
            result.update(status='affected_library_closure_compiled_and_consumer_checked',
                          rebuilt_modules=len(plan['rebuild_order']), fresh_runtime_files=len(fresh),
                          fresh_runtime_bytes=sum(row['bytes'] for row in fresh),
                          context_files=len(context['entries']), consumer_compile_exit=0,
                          wrong_dispatch_exit=code,
                          registry_delta=dict(removed=sorted(removed), added=sorted(added)))
        finally:
            guarded(W / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
            sync_retained([W / 'result.json'], [W])
            print(json.dumps(result))
    run_guarded(sources, action)


if __name__ == '__main__':
    main()
