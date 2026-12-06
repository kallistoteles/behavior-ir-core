"""Acquire actual stdlib bodies through direct strict Charon; no proof acceptance."""
import hashlib
import json
import os
import sys
from pathlib import Path
R = Path('/data/repos/behavior-ir-core-033')
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
W = P / 'native104-library002'
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, GateRunner37, allocation_check
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from admission_native081 import checked_file, checked_tool
from admission_batch082 import run_guarded
from native_command082 import capture
from native_library104_inspect import required_bodies, required_roots
from retention_io068 import sync_retained
sha = lambda b: hashlib.sha256(b).hexdigest()
NAMES = ['native_library104.py', 'native_library104_inspect.py', 'native_library104.rs',
         'native-library104-expectations.json', 'native-read-source101-binding001.json',
         'native_command082.py', 'admission_native081.py', 'admission_batch082.py',
         'retention_io068.py']


def forecast():
    a = select_allocation(F, 'phase76')
    allocation_check(a)
    p, d = select_profile(F, 'core-work10g5-data3808')
    g = GateRunner37(profile_path=p, expected_sha=d, allocation_path=a)
    g.control_paths = (F,)
    u, f = observe(g)
    growth = dict(cache_growth=32*1024**2, temporary_growth=1024**2,
                  evidence_growth=64*1024, data_growth=64*1024)
    admit(g.limits, u, f, **growth)
    return dict(usage=u, free=f, projection=growth)


def libraries():
    binding = json.loads(read(F/'inputs/native-read-source101-binding001.json'))
    refs = {}
    for row in binding['selected_definitions']:
        parts = []
        for side in ['native', 'analysis']:
            r = row[side]
            p = Path(r['path'])
            b = read(p)
            assert (len(b), sha(b)) == (r['file_bytes'], r['file_sha256'])
            span = b[r['start_byte']:r['start_byte']+r['bytes']]
            assert sha(span) == r['sha256']
            parts.append(span)
            refs[str(p)] = checked_file(p)
        assert parts[0] == parts[1]
    n = P/'native104-source-intake001/result.json'
    num = json.loads(read(n))
    for side in ['native', 'analysis']:
        r = num[side]
        assert checked_file(Path(r['path'])) == r
        b = read(Path(r['path']))
        s = num['selected_definition']
        assert sha(b[s[side+'_start_byte']:s[side+'_start_byte']+s['bytes']]) == s['sha256']
        refs[r['path']] = r
    refs[str(n)] = checked_file(n)
    refs[str(F/'inputs/native-read-source101-binding001.json')] = checked_file(F/'inputs/native-read-source101-binding001.json')
    return list(refs.values())


def main():
    assert sys.argv[1:] in [['prepare'], ['run']]
    binding = F/'inputs/native-library104-binding002.json'
    if sys.argv[1] == 'prepare':
        assert not guarded(P/'active-tree.json').exists()
        guarded(W).mkdir(mode=0o700, exist_ok=False)
        for name in NAMES:
            guarded(W/name).write_bytes(read(F/'inputs'/name))
        source_hashes = {n: sha(read(W/n)) for n in NAMES}
        guarded(W/'source-before.json').write_text(json.dumps(source_hashes)+'\n')
        sync_retained([*[W/n for n in NAMES], W/'source-before.json'], [W, P])
        before = forecast()
        expected = json.loads(read(W/'native-library104-expectations.json'))
        assert checked_file(F/'inputs/native_library104.rs') == expected['probe']
        red = read(E/'native-library104-red001.json')
        assert json.loads(red)['producer_controller_implementation'] == 'not_yet_created'
        assert [x['label'] for x in json.loads(red)['controls']] == [
            'actual_old_opaque_IR', 'local_shadow', 'wrong_namespace']
        assert json.loads(red)['expected'] == checked_file(F/'inputs/native-library104-expectations.json')
        tools = json.loads(read(F/'inputs/tools.json'))
        guarded(W/'compiled').mkdir(mode=0o700)
        argv = [tools['analysis']['charon']['path'], 'rustc', *expected['charon_options'],
                *[a for n in expected['local_roots'] for a in ['--start-from', 'crate::'+n]],
                '--dest-file', str(W/'native104probe.llbc'), '--',
                '--crate-name', 'native104probe', '--crate-type', 'lib', '--edition=2021',
                '--emit=metadata', '--out-dir', str(W/'compiled'), str(W/'native_library104.rs')]
        plan = dict(source_hashes=source_hashes, tools_sha256=sha(read(F/'inputs/tools.json')),
                    library_sources=libraries(), expected=expected, red_sha256=sha(red),
                    argv=argv, raw_max_bytes=8*1024**2, preflight=before,
                    scope=expected['scope'], whole_product_complete=False)
        guarded(W/'plan.json').write_text(json.dumps(plan, indent=2)+'\n')
        guarded(binding).write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n')
        sync_retained([W/'plan.json', binding], [W, W/'compiled', binding.parent])
        print(json.dumps(dict(prepared=True, preflight=before)))
        return
    plan = json.loads(read(W/'plan.json'))
    tools = json.loads(read(F/'inputs/tools.json'))

    def sources():
        assert sha(read(W/'plan.json')) == json.loads(read(binding))['plan_sha256']
        for n, digest in plan['source_hashes'].items():
            assert sha(read(W/n)) == sha(read(F/'inputs'/n)) == digest
        assert sha(read(F/'inputs/tools.json')) == plan['tools_sha256']
        assert sha(read(E/'native-library104-red001.json')) == plan['red_sha256']
        assert libraries() == plan['library_sources']
        checked_tool(tools['analysis']['charon'])
        checked_tool(tools['analysis']['rustc'])

    def action():
        before = forecast()
        env = {**os.environ, **tools['analysis_environment'], 'TMPDIR': str(P/'tmp')}
        result = dict(status='actual_stdlib104_acquisition_not_completed', preflight=before,
                      scope=plan['scope'], generated_proof_status='not_run',
                      native_correspondence='unestablished', whole_product_complete=False)
        try:
            capture(W, 'charon', plan['argv'], env, expected={0}, timeout=180,
                    max_bytes=1024**2, file_limit_bytes=plan['raw_max_bytes'])
            result['charon_succeeded'] = True
            raw = read(W/'native104probe.llbc')
            assert 0 < len(raw) <= plan['raw_max_bytes']
            result['IR'] = checked_file(W/'native104probe.llbc')
            ir = json.loads(raw)
            opts = ir['translated']['options']
            assert str(opts['preset']).lower() == 'aeneas' and str(opts['mir']).lower() == 'promoted'
            assert opts['include'] == ['core::str', 'core::num']
            assert opts['opaque'] == opts['exclude'] == []
            assert opts['start_from'] == ['crate::'+n for n in plan['expected']['local_roots']]
            assert all(opts[k] is False for k in ['no_typecheck', 'no_normalize', 'skip_borrowck'])
            result['required_library_bodies'] = required_bodies(ir, plan['expected']['required_core_str_methods'])
            functions = [f for f in ir['translated']['fun_decls'] if f is not None]
            probe = read(W/'native_library104.rs').decode()
            roots = required_roots(functions, probe, plan['expected']['local_roots'])
            result['function_inventory'] = [dict(name=f['item_meta']['name'],
                local=f['item_meta']['is_local'], has_errors=f['item_meta']['has_errors'],
                body_kind=next(iter(f['body'])) if isinstance(f['body'], dict) else str(f['body'])) for f in functions]
            result['actual_options'] = opts
            result['status'] = 'actual_stdlib104_required_bodies_acquired'
        finally:
            guarded(W/'result.json').write_text(json.dumps(result, indent=2)+'\n')
            sync_retained([W/'result.json'], [W])
            print(json.dumps(dict(status=result['status'], result_sha256=sha(read(W/'result.json')),
                                 whole_product_complete=False)))
    run_guarded(sources, action)


if __name__ == '__main__':
    main()
