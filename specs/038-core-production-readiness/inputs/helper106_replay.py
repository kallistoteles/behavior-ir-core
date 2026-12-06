"""One-off strict translation diagnostic. Not proof/orchestration acceptance."""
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
W = P/'typing-extractions/helper106replay002'
G = W/'generated'
OLD = P/'typing-extractions/nativehelper106001'
CONTEXT = P/'typing-extractions/ascii099leafreplay001/plan.json'
sys.path[:0] = [str(R/'experiments/kernel037'), str(F/'inputs')]
from runner import read, guarded, GateRunner37, allocation_check
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from phase_profile_logic import require_closed
from admission_native081 import checked_file
from admission_batch082 import run_guarded
from native_command082 import capture
from ir_stream084 import checked_reference
from ir_seekable084 import seekable_ir, named_input
from guarded_inventory076 import walk_regular_files
from retention_io068 import sync_retained
from ascii_leaf_replay099 import producer, sha_tool, SDK, BASH, SHA256SUM, NIX, OFFICIAL_KEY
from toolchain_metadata094 import metadata_environment, verify_tool_references
from native_stdlib105 import origin as compiler_origin
sha = lambda b: hashlib.sha256(b).hexdigest()


def main():
    assert sys.argv[1:] in [['prepare'], ['run']]
    binding = F/'inputs/helper106-replay-binding002.json'
    names = ['helper106_replay.py', 'helper106_diagnostic_input.py',
             'helper106-diagnostic-input-derivation.json', 'helper106_inspect.py',
             'helper106-expectations.json', 'native_library104_inspect.py',
             'core_iterator097_calls.py', 'source_manifest.py', 'native_stdlib105.py', 'ascii_leaf_replay099.py', 'core_ir097b_exec.sh',
             'ir_stream084.py', 'ir_seekable084.py', 'guarded_inventory076.py',
             'native_command082.py', 'admission_native081.py', 'admission_batch082.py',
             'retention_io068.py', 'toolchain_metadata094.py']

    def forecast(preparing=False):
        a = select_allocation(F, 'phase78')
        allocation_check(a)
        p, d = select_profile(F, 'core-work10g75-data3792')
        g = GateRunner37(profile_path=p, expected_sha=d, allocation_path=a)
        g.control_paths = (F,)
        u, f = observe(g)
        growth = dict(cache_growth=(128 if preparing else 64)*1024**2, temporary_growth=8*1024**2,
                      evidence_growth=192*1024, data_growth=192*1024)
        admit(g.limits, u, f, **growth)
        return dict(usage=u, free=f, projection=growth)

    def origin():
        n = 'helper106-extract001'
        rr, aa = read(E/n/'receipt.json'), read(E/(n+'-source-after.json'))
        require_closed(json.loads(rr), json.loads(aa), {1})
        output = read(E/n/'stdout.txt')
        assert sha(output) == json.loads(rr)['stdout_sha256']
        result_raw = read(OLD/'result.json'); result = json.loads(result_raw)
        assert json.loads(output) == result
        assert result['charon_succeeded'] is True and result['inspection_succeeded'] is False
        assert result['completed'] == ['link-smoke','charon'] and result['body_closure'] is None
        assert result['aeneas_status'] == 'not_run_separate_step_required'
        refs = []
        for stem, code in [('charon',0),('inspector',1)]:
            ref = checked_file(OLD/(stem+'.command.json')); refs.append(ref)
            cmd = json.loads(read(Path(ref['path'])))
            assert cmd['exit_code'] == code and cmd['timeout'] is False and cmd['error'] is None
            for stream in cmd['streams'].values():
                assert checked_file(Path(stream['path'])) == stream; refs.append(stream)
        assert b'Native104MissingStructured:is_char_boundary' in read(OLD/'inspector.stderr.txt')
        raw = read(OLD/'plan.json'); original = json.loads(raw)
        assert sha(raw) == json.loads(read(F/'inputs/helper106-extract-binding001.json'))['plan_sha256']
        expected = json.loads(read(F/'inputs/helper106-expectations.json'))
        candidate = Path(expected['candidate_source_root'])
        subject = read(candidate/'candidate-subject.json')
        assert subject == read(OLD/'candidate-subject.json')
        assert sha(subject) == original['candidate_subject_sha256'] == expected['candidate_subject_sha256']
        for ref in original['protected_libraries']+original['native_producer_refs']:
            assert checked_file(Path(ref['path'])) == ref
        reference = json.loads(read(OLD/'artifact.json')); checked_reference(reference)
        assert reference['raw_bytes'] == 1010113
        assert reference['raw_sha256'] == '9143840dfecdc51caef03cf44467f4126bd05c2938ad294212bb6faa5cd15bcf'
        archive = checked_file(OLD/'behavior_core.llbc.gz')
        assert archive == result['artifact']
        assert (archive['bytes'],archive['sha256']) == (reference['compressed_bytes'],reference['compressed_sha256'])
        subject_doc=json.loads(read(OLD/'subject.json'))
        assert subject_doc['plan_sha256'] == sha(raw)
        assert subject_doc['source_root'] == str(candidate)
        assert subject_doc['source_mode'] == 'isolated_candidate_not_production'
        assert subject_doc['config'] == original['config']
        assert json.loads(read(OLD/'charon.command.json'))['argv'] == original['charon']
        for row in subject_doc['source_bindings']:
            assert sha(read(candidate/row['path'])) == row['sha256']
        return dict(receipt_sha256=sha(rr),after_sha256=sha(aa),result_sha256=sha(result_raw),
            original_plan_sha256=sha(raw),subject_sha256=sha(read(OLD/'subject.json')),
            command_and_stream_refs=refs,archive=archive,reference=reference,
            original_named_body_acquisition_succeeded=False)

    def compiler():
        qualified = compiler_origin()
        result=json.loads(read(P/'typing-extractions/sharedstr105build008/result.json'))
        archive=result['compiler']['canonical']; raw=result['compiler']['binary']
        assert checked_file(Path(archive['path'])) == archive
        assert (archive['bytes'],archive['sha256']) == (13963927,'9cc89aefbb799cc7bf7967d61788e1bc349ad0481a8d09e45ca4dfea14f96708')
        assert (raw['bytes'],raw['sha256']) == (51553864,'e856a643058bcf75116746220ba56bd4024fc640f4cd33e04ef031aa253f7632')
        return dict(origin=qualified,archive=archive,raw_identity=raw)

    if sys.argv[1] == 'prepare':
        assert not guarded(P/'active-tree.json').exists()
        guarded(W).mkdir(mode=0o700)
        for n in names:
            guarded(W/n).write_bytes(read(F/'inputs'/n))
        source_hashes = {n: sha(read(W/n)) for n in names}
        guarded(W/'source-before.json').write_text(json.dumps(source_hashes,sort_keys=True)+'\n')
        sync_retained([*[W/n for n in names],W/'source-before.json'],[W])
        before = forecast(preparing=True)
        context = json.loads(read(CONTEXT))
        upstream = origin()
        for ref in [context['binary'], context['compressed_binary'], context['bash']]:
            assert checked_file(Path(ref['path'])) == ref
        assert sha_tool() == context['sha256sum']
        verify_tool_references(context['tool_invocations'])
        assert producer('toolchain097-build006', {0}) == context['tool_producer']
        assert producer('trait-matrix097001', {0}) == context['matrix_producer']
        for name in ['behavior_core.llbc.gz','artifact.json','subject.json']:
            guarded(W/name).write_bytes(read(OLD/name))
        archive=guarded(W/'behavior_core.llbc.gz')
        reference=upstream['reference']
        custody=compiler()
        binary=guarded(W/'aeneas-sharedstr105.exe')
        length=0; digest=hashlib.sha256(); magic=b''
        with guarded(Path(custody['archive']['path'])).open('rb') as encoded:
            with gzip.GzipFile(fileobj=encoded,mode='rb') as decoded, binary.open('xb') as out:
                while True:
                    block=decoded.read(1024**2)
                    if not block: break
                    if not magic: magic=block[:4]
                    length+=len(block)
                    assert length <= 64*1024**2
                    out.write(block); digest.update(block)
        assert length==custody['raw_identity']['bytes'] and digest.hexdigest()==custody['raw_identity']['sha256']
        assert magic==b'\x7fELF'
        binary.chmod(0o700)
        guarded(G).mkdir(mode=0o700)
        plan = dict(source_hashes=source_hashes, origin=upstream,
                    tool_context_sha256=sha(read(CONTEXT)), context=context,
                    archive=checked_file(archive), reference=reference, preflight=before,
                    compiler105=custody,binary105=checked_file(binary),
                    subject_sha256=sha(read(W/'subject.json')),
                    scope='Strict diagnostic on unchanged actual106 IR from a FAILED named-boundary acquisition. Fresh complete source/root/options validation precedes translation; original gate remains failed, no inline-equivalence theorem or native/helper/Core/product acceptance.',
                    whole_product_complete=False)
        guarded(W/'plan.json').write_text(json.dumps(plan, indent=2)+'\n')
        guarded(binding).write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n')
        sync_retained([*[W/n for n in names], W/'artifact.json', W/'subject.json', archive, binary, W/'plan.json', binding],
                      [W, G, P, binding.parent])
        print(json.dumps(dict(prepared=True, preflight=before)))
        return
    plan = json.loads(read(W/'plan.json'))
    c = plan['context']

    def sources():
        assert sha(read(W/'plan.json')) == json.loads(read(binding))['plan_sha256']
        for n, digest in plan['source_hashes'].items():
            assert sha(read(W/n)) == sha(read(F/'inputs'/n)) == digest
        assert origin() == plan['origin'] and sha(read(CONTEXT)) == plan['tool_context_sha256']
        assert compiler() == plan['compiler105']
        assert read(W/'artifact.json') == read(OLD/'artifact.json')
        assert json.loads(read(W/'artifact.json')) == plan['reference']
        assert sha(read(W/'subject.json')) == plan['subject_sha256'] == sha(read(OLD/'subject.json'))
        for ref in [c['binary'], c['compressed_binary'], c['bash'], plan['archive'], plan['binary105']]:
            assert checked_file(Path(ref['path'])) == ref
        assert sha_tool() == c['sha256sum']
        verify_tool_references(c['tool_invocations'])
        assert producer('toolchain097-build006', {0}) == c['tool_producer']
        assert producer('trait-matrix097001', {0}) == c['matrix_producer']

    def action():
        before = forecast()
        env = dict(metadata_environment(W, P/'tmp'), NIX_REMOTE=str(SDK), OCAMLRUNPARAM=c['ocaml_runparam'])
        prefix = [str(NIX), '--extra-experimental-features', 'nix-command', '--store', str(SDK),
                  '--option', 'gc-reserved-space', '0', '--option', 'builders', '', '--max-jobs', '0',
                  '--option', 'substitute', 'false', '--option', 'trusted-public-keys', OFFICIAL_KEY,
                  '--option', 'require-sigs', 'true']
        result = dict(status='strict_stdlib_translation_diagnostic_incomplete', preflight=before,
                      scope=plan['scope'], whole_orchestration_qualification='incomplete',
                      generated_proof_status='not_run', whole_product_complete=False)
        try:
            code,out,err=capture(W,'diagnostic-input',
                [sys.executable,'-B',str(W/'helper106_diagnostic_input.py'),str(W)],env,
                expected={0},timeout=180,max_bytes=8*1024**2,file_limit_bytes=32*1024**2)
            document=json.loads(out)
            assert checked_file(W/'diagnostic-input.json')==document['diagnostic_input']
            result['diagnostic_input']=document['diagnostic_input']
            result['original_named_body_acquisition_succeeded']=False
            with seekable_ir(W/'behavior_core.llbc.gz', plan['reference']) as fd:
                with named_input(W, fd):
                    assert stat.S_ISREG(os.fstat(fd).st_mode) and os.fstat(fd).st_size == plan['reference']['raw_bytes']
                    seals = fcntl.F_SEAL_WRITE | fcntl.F_SEAL_GROW | fcntl.F_SEAL_SHRINK
                    assert fcntl.fcntl(fd, fcntl.F_GET_SEALS) & seals == seals
                    assert os.readlink(W/'behavior_core.llbc') == '/proc/self/fd/'+str(fd)
                    argv = prefix+['shell', '--offline', *c['roots'], '--command', BASH,
                        str(W/'core_ir097b_exec.sh'), str(fd), plan['reference']['raw_sha256'], SHA256SUM,
                        plan['binary105']['path'], '-backend', 'lean', '-warnings-as-errors', '-emit-json',
                        '-strict-joins', '-split-files', '-gen-lib-entry', '-dest', str(G), str(W/'behavior_core.llbc')]

                    def spawn(*args, **kwargs):
                        previous = kwargs.get('preexec_fn')
                        def limits():
                            if previous:
                                previous()
                            resource.setrlimit(resource.RLIMIT_AS, (c['consumer_address_space_bytes'],)*2)
                        return subprocess.run(*args, **dict(kwargs, pass_fds=(fd,), preexec_fn=limits))

                    code, out, err = capture(W, 'aeneas', argv, env, expected={-6, 0, 1, 2},
                        timeout=600, spawn=spawn, max_bytes=8*1024**2, file_limit_bytes=64*1024**2)
                    lines = out.splitlines()
                    ir_marker = ('CORE038_POST_NIX_IR '+plan['reference']['raw_sha256']).encode()
                    gc_marker = ('CORE038_POST_NIX_OCAMLRUNPARAM '+c['ocaml_runparam']).encode()
                    handoff = len(lines)>1 and lines[0]==ir_marker and lines[1]==gc_marker and lines.count(ir_marker)==lines.count(gc_marker)==1
                    result.update(aeneas_exit_code=code, post_Nix_raw_and_gc_handoff_verified=handoff,
                                  status='strict_stdlib_translation_attempt_completed')
                    if code != 0 or not handoff:
                        raise SystemExit(1)
        finally:
            generated = [checked_file(p) for p in walk_regular_files(G, skip_protected=True,
                ignored_names=frozenset({'feature-before038.json'}))]
            assert len(generated) <= 512 and sum(r['bytes'] for r in generated) <= 32*1024**2
            result['generated_files'] = generated
            result['native_correspondence']='unestablished'
            result['proof_status']='not_checked'
            guarded(W/'result.json').write_text(json.dumps(result, indent=2)+'\n')
            sync_retained([W/'result.json', *[Path(r['path']) for r in generated]], [W, G])
            print(json.dumps(dict(status=result['status'], result_sha256=sha(read(W/'result.json')),
                                 aeneas_exit_code=result.get('aeneas_exit_code'), whole_product_complete=False)))
    run_guarded(sources, action)


if __name__ == '__main__':
    main()
