"""Ask the pinned Lean compiler for every local module's actual dependencies."""
import hashlib
import json
import os
import sys
from pathlib import Path

R = Path('/data/repos/behavior-ir-core-033')
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
W = P / 'library093-dependencies001'
OLD = P / 'stdlib092-model-red003'
GREEN = P / 'stdlib092-model-green009'
NAMES = ['library_dependencies093.py', 'library_rebuild093.py',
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
from library_rebuild093 import resolve_dependencies, rebuild_order

sha = lambda raw: hashlib.sha256(raw).hexdigest()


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
        growth = dict(cache_growth=24 * 1024**2, temporary_growth=8 * 1024**2,
                      evidence_growth=384 * 1024, data_growth=384 * 1024)
        admit(gate.limits, usage, free, **growth)
        require_closed(json.loads(read(E / 'stdmap092-model-green009/receipt.json')),
                       json.loads(read(E / 'stdmap092-model-green009-source-after.json')), {0})
        config = json.loads(read(F / 'inputs/tools.json'))
        backend = Path(config['backend'])
        manifest = json.loads(read(GREEN / 'library-manifest.json'))
        rows = [row for row in manifest['entries'] if row['path'].endswith('.olean')]
        assert len(rows) == 272
        sources = []
        total = 0
        for row in rows:
            name = row['path'][:-len('.olean')]
            relative = name + '.lean'
            source = guarded(backend / relative)
            raw = read(source)
            total += len(raw)
            assert total <= 8 * 1024**2
            target = guarded(W / 'project' / relative)
            target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            target.write_bytes(raw)
            sources.append(dict(module=name.replace('/', '.'), relative=relative,
                                original=str(source), bytes=len(raw), sha256=sha(raw)))
        assert len({row['module'] for row in sources}) == 272
        consumer = read(F / 'inputs/stdmap_model092.lean')
        assert consumer.count(b'public import Aeneas.Std.Core.Iter') == 1
        consumer = consumer.replace(b'public import Aeneas.Std.Core.Iter', b'public import Aeneas')
        guarded(W / 'project/LibraryConsumer093.lean').write_bytes(consumer)
        guarded(W / 'compiled').mkdir(mode=0o700)
        quality = json.loads(read(E / 'current-native-quality-022.json'))
        verify(R, E, quality['files_manifest'])
        plan = dict(source_hashes={name: sha(read(W / name)) for name in NAMES},
                    sources=sources, source_bytes=total, native_baseline=quality['files_manifest'],
                    consumer_sha256=sha(consumer),
                    library_manifest_sha256=sha(read(GREEN / 'library-manifest.json')),
                    candidate_source_sha256=sha(read(GREEN / 'project/Aeneas/Std/Core/Iter.lean')),
                    preflight=dict(usage=usage, free=free, projection=growth),
                    scope='Actual compiler dependency inventory and old-library consumer red only. No library rebuild, Rust correspondence, new translator or production acceptance.',
                    whole_product_complete=False)
        guarded(W / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
        guarded(F / 'inputs/library-dependencies093-binding001.json').write_text(
            json.dumps(dict(plan_sha256=sha(read(W / 'plan.json')))) + '\n')
        sync_retained([W / 'plan.json', W / 'project/LibraryConsumer093.lean'], [W, W / 'project'])
        print(json.dumps(dict(prepared=True, modules=len(sources), source_bytes=total)))
        return
    if mode != 'run':
        raise ValueError('LibraryDependenciesMode')
    binding = json.loads(read(F / 'inputs/library-dependencies093-binding001.json'))
    assert sha(read(W / 'plan.json')) == binding['plan_sha256']
    plan = json.loads(read(W / 'plan.json'))
    from model_gate import tools
    from nonpos_lean_probe_v2 import dependency_library_paths
    config = tools()
    sdk = Path(config['sdk'])
    backend = Path(json.loads(read(F / 'inputs/tools.json'))['backend'])
    external = dependency_library_paths(backend)
    imports = OLD / 'imports'
    environment = {**os.environ, **config['environment'],
                   'LEAN_PATH': os.pathsep.join(map(str, [imports, *external])),
                   'LEAN_NUM_THREADS': '1', 'MALLOC_ARENA_MAX': '2', 'TMPDIR': str(P / 'tmp')}
    environment.pop('LD_PRELOAD', None)
    argv = [str(sdk / 'bin/lean'), '-j1', '-s131072', '-M4096', '-R', str(W / 'project')]

    def sources():
        assert sha(read(W / 'plan.json')) == binding['plan_sha256']
        for name, digest in plan['source_hashes'].items():
            assert sha(read(W / name)) == sha(read(F / 'inputs' / name)) == digest
        for row in plan['sources']:
            for path in [Path(row['original']), W / 'project' / row['relative']]:
                raw = read(path)
                assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
        assert sha(read(W / 'project/LibraryConsumer093.lean')) == plan['consumer_sha256']
        assert sha(read(GREEN / 'library-manifest.json')) == plan['library_manifest_sha256']
        assert sha(read(GREEN / 'project/Aeneas/Std/Core/Iter.lean')) == plan['candidate_source_sha256']
        manifest = json.loads(read(GREEN / 'library-manifest.json'))
        for row in manifest['entries']:
            raw = read(imports / row['path'])
            assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
        verify(R, E, plan['native_baseline'])

    def action():
        result = dict(scope=plan['scope'], whole_product_complete=False)
        try:
            code, out, err = capture(W, 'old-consumer', [*argv, '-o',
                str(W / 'compiled/LibraryConsumer093.olean'),
                str(W / 'project/LibraryConsumer093.lean')], environment,
                expected={1}, timeout=180, max_bytes=8 * 1024**2, file_limit_bytes=8 * 1024**2)
            assert b'map' in out + err
            result['old_consumer_exit'] = code
            modules = {row['module']: row['relative'][:-len('.lean')] + '.olean'
                       for row in plan['sources']}
            graph = {}
            for ordinal, row in enumerate(plan['sources']):
                label = 'deps-' + str(ordinal).zfill(3)
                code, out, err = capture(W, label, [*argv, '--deps',
                    str(W / 'project' / row['relative'])], environment,
                    expected={0}, timeout=90, max_bytes=1024**2, file_limit_bytes=1024**2)
                graph[row['module']] = resolve_dependencies(out, imports, modules,
                                                            [sdk / 'lib/lean', *external])
            order = rebuild_order(graph, {'Aeneas.Std.Core.Iter'})
            assert 'Aeneas' in order and 'Aeneas.Std' in order and len(graph) == 272
            selected = {name.replace('.', '/') for name in order}
            manifest = json.loads(read(GREEN / 'library-manifest.json'))
            old_bytes = sum(row['bytes'] for row in manifest['entries']
                            if any(row['path'].startswith(name + '.') for name in selected))
            dependency = dict(graph=graph, rebuild_order=order, changed=['Aeneas.Std.Core.Iter'],
                              complete_local_modules=272, selected_old_artifact_bytes=old_bytes,
                              actual_compiler_deps=True)
            guarded(W / 'dependencies.json').write_text(json.dumps(dependency, indent=2) + '\n')
            result.update(status='compiler_dependency_graph_and_old_consumer_red_observed',
                          modules=272, affected_modules=len(order),
                          selected_old_artifact_bytes=old_bytes, rebuild_order=order)
        finally:
            guarded(W / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
            sync_retained([W / 'result.json'], [W])
            print(json.dumps(result))
    run_guarded(sources, action)


if __name__ == '__main__':
    main()
