"""One-off private compiler experiment; complete Core correspondence stays open.

Reuses only the explicitly mutable Dune workspace. Source replacements are
retained and restored. The retired old executable remains absent, the active
097 tool remains untouched, and new compiler bytes get complete gzip custody.
"""
import fcntl
import gzip
import hashlib
import io
import json
import os
import resource
import stat
import subprocess
import sys
from pathlib import Path

R = Path('/data/repos/behavior-ir-core-033')
F = R/'specs/038-core-production-readiness'
E = F/'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
W = P/'typing-extractions/sharedstr105build008'
B = P/'toolchain097-build002/build'
G = W/'generated'
LIB = P/'library097-abi002'
SDK = P/'ocaml096-private-store001'
sys.path[:0] = [str(R/'experiments/kernel037'), str(F/'inputs')]
from runner import read, guarded, GateRunner37, allocation_check
from run import select_profile, select_allocation
from phase_profile_logic import require_closed
from guarded_storage079 import observe, admit
from admission_native081 import checked_file
from admission_batch082 import run_guarded
from native_command082 import capture
from retention_io068 import sync_retained
from source_manifest import verify
from toolchain_metadata094 import metadata_environment, verify_tool_references, NIX
from toolchain_closure095 import OFFICIAL_KEY
from translator_trait097b import workspace, roundtrip, compress
from ir_stream084 import compress_ir
from ir_seekable084 import seekable_ir, named_input
from guarded_inventory076 import walk_regular_files
from ascii_leaf_replay099 import sha_tool

H = lambda b: hashlib.sha256(b).hexdigest()
VERSION = '1dc8ad31b1b0-sharedstr105b'
NAMES = ['shared_str105_build.py', 'SharedStrBytes105.ml',
         'SharedStrBytes105Tests.ml', 'shared-str105-tests-first.json',
         'shared-str105-tests-first.ml', 'shared-str105-test-import-amendment.json',
         'shared-str105-test-revision002.json', 'shared-str105-test-revision003.json', 'shared-str105-test-revision004.json', 'shared-str105-test-revision005.json', 'shared-str105-test-revision006.json', 'shared-str105-test-revision007.json', 'shared-str105-test-revision008.json', 'shared-str105-test-revision009.json', 'shared-str105-tests-revision009.ml',
         'shared-str105-test-revision010.json',
         'shared-str105-tests-revision002.ml', 'shared-str105-before-region-repair.ml',
         'shared-str105-source.json',
         'shared-str105-ExtractBuiltin.ml', 'shared-str105-Main.ml',
         'shared-str105-dune', 'compiler-abi097-extract.ml.gz',
         'compiler-abi097-source.json', 'BuiltinTraitABI097.ml',
         'translator_trait097b.py', 'core_ir097b_exec.sh', 'ir_stream084.py',
         'ir_seekable084.py', 'guarded_inventory076.py', 'native_command082.py',
         'admission_native081.py', 'admission_batch082.py', 'retention_io068.py',
         'toolchain_metadata094.py', 'ascii_leaf_replay099.py', 'resource_profile105.py',
         'profile-core-work10g75-data3792.json', 'resource-amendment-012.json']


def forecast(data_bytes):
    a = select_allocation(F, 'phase77')
    allocation_check(a)
    p, d = select_profile(F, 'core-work10g75-data3792')
    gate = GateRunner37(profile_path=p, expected_sha=d, allocation_path=a)
    gate.control_paths = (F,)
    u, f = observe(gate)
    # Native link (~51MB) and replacement archive (~19MB) dominate the peak;
    # no second operational copy or separate unit executable is produced.
    growth = dict(cache_growth=76*1024**2, temporary_growth=2*1024**2,
                  evidence_growth=data_bytes, data_growth=data_bytes)
    admit(gate.limits, u, f, **growth)
    return dict(usage=u, free=f, projection=growth)


def main():
    assert sys.argv[1:] in [['prepare'], ['run']]
    binding = F/'inputs/shared-str105-build-binding008.json'
    original_plan = read(P/'toolchain097-build002/plan.json')
    previous = json.loads(original_plan)
    retired = json.loads(read(P/'reclaim-old-tool097001/result.json'))
    binary_path = Path(retired['retired']['path'])
    assert binary_path == B/'_build/default/aeneas/main.exe'
    if sys.argv[1] == 'prepare':
        assert not guarded(P/'active-tree.json').exists()
        assert not guarded(binary_path).exists()
        guarded(W).mkdir(mode=0o700, exist_ok=False)
        guarded(G).mkdir(mode=0o700)
        guarded(W/'custody').mkdir(mode=0o700)
        for n in NAMES:
            guarded(W/n).write_bytes(read(F/'inputs'/n))
        changes = json.loads(read(W/'shared-str105-source.json'))['changes']
        for row in changes:
            if 'retained_source' in row:
                payload=read(Path(row['retained_source']))
                assert H(payload)==row['candidate_sha256']
                guarded(W/row['candidate']).write_bytes(payload)
        workspace(previous)
        for name in ['toolchain097-build006', 'reclaim-old-tool097001', 'native104-library002']:
            require_closed(json.loads(read(E/name/'receipt.json')),
                           json.loads(read(E/(name+'-source-after.json'))), {0})
        parent = json.loads(read(P/'toolchain097-build004/plan.json'))
        c = json.loads(read(P/'typing-extractions/native104aeneas002/plan.json'))['context']
        active = json.loads(read(P/'toolchain097-build006/result.json'))['binary']
        assert checked_file(Path(active['path'])) == active
        meta = json.loads(read(W/'compiler-abi097-source.json'))
        candidate = gzip.decompress(read(W/'compiler-abi097-extract.ml.gz'))
        assert H(candidate) == meta['candidate_sha256']
        guarded(W/'Extract-candidate.ml').write_bytes(candidate)
        ir = read(P/'native104-library002/native104probe.llbc')
        assert H(ir) == '1ab84d947a175f5c04313cfffba44f6cdb2fa50d952b8102c9fc3436d7547aa0'
        with guarded(W/'input.llbc.gz').open('xb') as out:
            reference = compress_ir(io.BytesIO(ir), out, raw_limit=1024**2,
                                    compressed_limit=1024**2)
        quality = json.loads(read(E/'current-native-quality-022.json'))
        verify(R, E, quality['files_manifest'])
        changes = json.loads(read(W/'shared-str105-source.json'))['changes']
        for row in changes:
            assert H(read(B/row['destination'])) == row['base_sha256']
            assert H(read(W/row['candidate'])) == row['candidate_sha256']
        for name in ['SharedStrBytes105.ml', 'SharedStrBytes105Tests.ml']:
            assert not guarded(B/'aeneas'/name).exists()
        env = dict(metadata_environment(W, P/'tmp'), NIX_REMOTE=str(SDK),
                   OCAMLPATH=parent['environment']['OCAMLPATH'],
                   AENEAS_VERSION=VERSION, DUNE_CACHE='disabled',
                   OCAMLRUNPARAM=c['ocaml_runparam'])
        plan = dict(source_hashes={n: H(read(W/n)) for n in NAMES},
                    base_plan_sha256=H(original_plan), changes=changes,
                    registry_sha256=H(read(LIB/'registry.stdout.txt')),
                    extract_candidate_sha256=H(candidate),
                    active_binary=active, old_binary_absent=True,
                    retired_result_sha256=H(read(P/'reclaim-old-tool097001/result.json')),
                    roots=parent['roots'], environment=env, context=c,
                    reference=reference, archive=checked_file(W/'input.llbc.gz'),
                    native_manifest=quality['files_manifest'],
                    preflight=forecast(384*1024),
                    scope='Private narrow shared-str byte-view compiler diagnostic, exact actual104 IR, all097 ABI fixes retained. Ordinary compiler boundary. No complete source/Core/provenance theorem or production acceptance.',
                    whole_orchestration_qualification='incomplete', whole_product_complete=False)
        guarded(W/'plan.json').write_text(json.dumps(plan, indent=2)+'\n')
        guarded(binding).write_text(json.dumps(dict(plan_sha256=H(read(W/'plan.json'))))+'\n')
        sync_retained([*[W/n for n in NAMES], W/'shared-str105-PrePasses.ml', W/'Extract-candidate.ml',
                       W/'input.llbc.gz', W/'plan.json', binding],
                      [W, G, W/'custody', W.parent, binding.parent])
        print(json.dumps(dict(prepared=True, preflight=plan['preflight'])))
        return

    plan = json.loads(read(W/'plan.json'))
    def sources():
        assert H(read(W/'plan.json')) == json.loads(read(binding))['plan_sha256']
        assert H(read(P/'toolchain097-build002/plan.json')) == plan['base_plan_sha256']
        for n, digest in plan['source_hashes'].items():
            assert H(read(W/n)) == H(read(F/'inputs'/n)) == digest
        assert checked_file(Path(plan['active_binary']['path'])) == plan['active_binary']
        for row in plan['changes']:
            origin=Path(row['retained_source']) if 'retained_source' in row else F/'inputs'/row['candidate']
            assert H(read(origin))==H(read(W/row['candidate']))==row['candidate_sha256']
        assert checked_file(W/'input.llbc.gz') == plan['archive']
        assert H(read(LIB/'registry.stdout.txt')) == plan['registry_sha256']
        assert H(read(W/'Extract-candidate.ml')) == plan['extract_candidate_sha256']
        assert H(read(P/'reclaim-old-tool097001/result.json')) == plan['retired_result_sha256']
        verify_tool_references(plan['context']['tool_invocations'])
        assert sha_tool() == plan['context']['sha256sum']
        workspace(previous)
        assert not guarded(binary_path).exists()
        verify(R, E, plan['native_manifest'])

    def action():
        before = forecast(192*1024)
        c = plan['context']
        prefix = [str(NIX), '--extra-experimental-features', 'nix-command', '--store',
                  str(SDK), '--option', 'gc-reserved-space', '0', '--option', 'builders',
                  '', '--max-jobs', '0', '--option', 'substitute', 'false', '--option',
                  'trusted-public-keys', OFFICIAL_KEY, '--option', 'require-sigs', 'true']
        shell = prefix+['shell', '--offline', *plan['roots'], '--command']
        env = dict(plan['environment'])
        paths = {B/row['destination']: read(W/row['candidate']) for row in plan['changes']}
        paths.update({B/'aeneas/extract/Extract.ml': read(W/'Extract-candidate.ml'),
                      B/'aeneas/extract/ExtractBuiltinLean.ml': read(LIB/'registry.stdout.txt'),
                      B/'aeneas/dune': read(W/'shared-str105-dune')})
        additions = {B/'aeneas/extract/BuiltinTraitABI.ml': read(W/'BuiltinTraitABI097.ml'),
                     B/'aeneas/SharedStrBytes105.ml': read(W/'SharedStrBytes105.ml'),
                     B/'aeneas/SharedStrBytes105Tests.ml': read(W/'SharedStrBytes105Tests.ml')}
        originals = []
        report = dict(status='shared_str_compiler_started', preflight=before,
                      historical_paths_restored=False, scope=plan['scope'],
                      whole_orchestration_qualification='incomplete', whole_product_complete=False)
        mutated = False
        def command(label, args, expected={0}, timeout=600, spawn=None):
            kw = {} if spawn is None else dict(spawn=spawn)
            return capture(W, label, args, env, expected=expected, timeout=timeout,
                           max_bytes=8*1024**2, file_limit_bytes=64*1024**2, **kw)
        try:
            for i, path in enumerate([*paths, B/'_build/log']):
                raw = read(path)
                saved = guarded(W/'custody'/('original-'+str(i)))
                saved.write_bytes(raw)
                originals.append(dict(path=str(path), copy=checked_file(saved),
                                      mode=stat.S_IMODE(path.lstat().st_mode)))
            ledger = guarded(W/'custody/index.json')
            ledger.write_text(json.dumps(dict(originals=originals,
                additions={str(k): H(v) for k,v in additions.items()},
                binary_originally_absent=True, restoration_required=True), indent=2)+'\n')
            sync_retained([ledger, *[Path(x['copy']['path']) for x in originals]], [ledger.parent,W])
            mutated = True
            for path, data in {**paths, **additions}.items():
                guarded(path).write_bytes(data)
            def candidates():
                for path, data in {**paths, **additions}.items():
                    assert read(path) == data
            candidates()
            _,help_out,help_err=command('dune-help',shell+['dune','build','--help=plain'],timeout=60)
            assert b'--stop-on-first-error' in help_out+help_err
            command('dune-build', shell+['dune', 'build', '--stop-on-first-error', '--root', str(B), '--profile',
                'release', '--display', 'short', '-j', '1', 'aeneas/main.exe'], timeout=900)
            candidates()
            built = checked_file(binary_path)
            canonical = guarded(W/'aeneas-sharedstr105.exe.gz')
            compress(binary_path, canonical, 16*1024**2)
            roundtrip(canonical, built)
            sync_retained([canonical], [W])
            report['compiler'] = dict(binary=built, canonical=checked_file(canonical))
            _,version_out,version_err=command('translator-version', shell+[str(binary_path), '-version'])
            assert VERSION.encode() in version_out+version_err
            with seekable_ir(W/'input.llbc.gz', plan['reference']) as fd:
                with named_input(W, fd):
                    seals=fcntl.F_SEAL_WRITE|fcntl.F_SEAL_GROW|fcntl.F_SEAL_SHRINK
                    assert fcntl.fcntl(fd,fcntl.F_GET_SEALS)&seals == seals
                    base = shell+[c['bash']['path'], str(W/'core_ir097b_exec.sh'),
                        str(fd), plan['reference']['raw_sha256'], c['sha256sum']['alias_path'], str(binary_path)]
                    def spawn(*args, **kwargs):
                        old = kwargs.get('preexec_fn')
                        def limits():
                            if old: old()
                            resource.setrlimit(resource.RLIMIT_AS, (c['consumer_address_space_bytes'],)*2)
                        return subprocess.run(*args, **dict(kwargs, pass_fds=(fd,), preexec_fn=limits))
                    def handoff(out):
                        lines=out.splitlines()
                        markers=[('CORE038_POST_NIX_IR '+plan['reference']['raw_sha256']).encode(),
                                 ('CORE038_POST_NIX_OCAMLRUNPARAM '+c['ocaml_runparam']).encode()]
                        assert lines[:2] == markers and all(lines.count(m)==1 for m in markers)
                    code,out,err=command('typed-controls', base+['-test-shared-str-view105',
                        str(W/'behavior_core.llbc')], spawn=spawn)
                    handoff(out)
                    assert b'shared string byte-view controls:' in out and b'passed' in out
                    report['typed_controls_exit_code']=code
                    code,out,err=command('aeneas', base+['-backend','lean','-warnings-as-errors',
                        '-emit-json','-strict-joins','-split-files','-gen-lib-entry','-dest',
                        str(G),str(W/'behavior_core.llbc')], expected={0,1,2,-6},spawn=spawn)
                    handoff(out)
                    report.update(status='shared_str_translation_attempt_completed',
                                  aeneas_exit_code=code, post_Nix_raw_and_gc_handoff_verified=True)
                    if code: raise SystemExit(1)
        except BaseException as failure:
            report.update(status='shared_str_compiler_or_translation_failed',error=type(failure).__name__+': '+str(failure))
            raise
        finally:
            try:
                if mutated:
                    restoration_errors=[]
                    # Retention failures must never bypass independent restoration.
                    try:
                        log = guarded(W/'custody/build-log-before-restore.txt')
                        log.write_bytes(read(B/'_build/log'))
                        sync_retained([log], [log.parent])
                    except BaseException as failure:
                        restoration_errors.append('log custody: '+repr(failure))
                    try:
                        if guarded(binary_path).exists():
                            present=checked_file(binary_path)
                            archive=W/'aeneas-sharedstr105.exe.gz'
                            if not archive.exists():
                                compress(binary_path,guarded(archive),16*1024**2)
                            roundtrip(archive,present)
                            sync_retained([archive], [W])
                            report['retained_compiler_custody']=dict(binary=present,archive=checked_file(archive))
                            binary_path.unlink()
                            sync_retained([], [binary_path.parent])
                    except BaseException as failure:
                        restoration_errors.append('compiler custody: '+repr(failure))
                    for row in originals:
                        try:
                            saved=Path(row['copy']['path'])
                            assert checked_file(saved)==row['copy']
                            guarded(Path(row['path'])).write_bytes(read(saved))
                            Path(row['path']).chmod(row['mode'])
                            assert read(Path(row['path']))==read(saved)
                            sync_retained([Path(row['path'])],[Path(row['path']).parent])
                        except BaseException as failure:
                            restoration_errors.append('restore '+row['path']+': '+repr(failure))
                    for path,data in additions.items():
                        try:
                            if guarded(path).exists():
                                actual=read(path)
                                if actual != data:
                                    saved=guarded(W/'custody'/('changed-'+path.name))
                                    saved.write_bytes(actual);sync_retained([saved],[saved.parent])
                                guarded(path).unlink();sync_retained([],[path.parent])
                        except BaseException as failure:
                            restoration_errors.append('remove new '+str(path)+': '+repr(failure))
                    try:
                        workspace(previous)
                        assert not guarded(binary_path).exists()
                        assert checked_file(Path(plan['active_binary']['path']))==plan['active_binary']
                    except BaseException as failure:
                        restoration_errors.append('restored workspace: '+repr(failure))
                    report['historical_paths_restored']=not restoration_errors
                    report['restoration_errors']=restoration_errors
                    ledger=guarded(W/'custody/index.json')
                    custody=json.loads(read(ledger));custody['restoration_required']=bool(restoration_errors)
                    ledger.write_text(json.dumps(custody,indent=2)+'\n');sync_retained([ledger],[ledger.parent])
                    if restoration_errors:
                        raise RuntimeError('SharedStr105RestorationIncomplete: '+repr(restoration_errors))
            finally:
                report['generated_files']=[checked_file(p)for p in walk_regular_files(G,
                    skip_protected=True,ignored_names=frozenset({'feature-before038.json'}))]
                report['original_IR_unchanged']=H(read(P/'native104-library002/native104probe.llbc'))==plan['reference']['raw_sha256']
                guarded(W/'result.json').write_text(json.dumps(report,indent=2)+'\n')
                sync_retained([W/'result.json',*[Path(r['path'])for r in report['generated_files']]], [W,G])
                print(json.dumps(dict(status=report['status'],result_sha256=H(read(W/'result.json')),
                    restored=report['historical_paths_restored'],aeneas_exit_code=report.get('aeneas_exit_code'),whole_product_complete=False)))
    run_guarded(sources, action)


if __name__ == '__main__':
    main()
