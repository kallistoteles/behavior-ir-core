"""One-off strict translation diagnostic. Not proof/orchestration acceptance."""
import fcntl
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
W = P/'typing-extractions/native104aeneas002'
G = W/'generated'
OLD = P/'native104-library002'
CONTEXT = P/'typing-extractions/ascii099leafreplay001/plan.json'
sys.path[:0] = [str(R/'experiments/kernel037'), str(F/'inputs')]
from runner import read, guarded, GateRunner37, allocation_check
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from phase_profile_logic import require_closed
from admission_native081 import checked_file
from admission_batch082 import run_guarded
from native_command082 import capture
from ir_stream084 import compress_ir
from ir_seekable084 import seekable_ir, named_input
from guarded_inventory076 import walk_regular_files
from retention_io068 import sync_retained
from ascii_leaf_replay099 import producer, sha_tool, SDK, BASH, SHA256SUM, NIX, OFFICIAL_KEY
from toolchain_metadata094 import metadata_environment, verify_tool_references
sha = lambda b: hashlib.sha256(b).hexdigest()


def main():
    assert sys.argv[1:] in [['prepare'], ['run']]
    binding = F/'inputs/aeneas104-diagnostic-binding002.json'
    names = ['aeneas104_diagnostic.py', 'ascii_leaf_replay099.py', 'core_ir097b_exec.sh',
             'ir_stream084.py', 'ir_seekable084.py', 'guarded_inventory076.py',
             'native_command082.py', 'admission_native081.py', 'admission_batch082.py',
             'retention_io068.py', 'toolchain_metadata094.py']

    def forecast():
        a = select_allocation(F, 'phase76')
        allocation_check(a)
        p, d = select_profile(F, 'core-work10g5-data3808')
        g = GateRunner37(profile_path=p, expected_sha=d, allocation_path=a)
        g.control_paths = (F,)
        u, f = observe(g)
        growth = dict(cache_growth=64*1024**2, temporary_growth=8*1024**2,
                      evidence_growth=192*1024, data_growth=192*1024)
        admit(g.limits, u, f, **growth)
        return dict(usage=u, free=f, projection=growth)

    def origin():
        n = OLD.name
        rr, aa = read(E/n/'receipt.json'), read(E/(n+'-source-after.json'))
        require_closed(json.loads(rr), json.loads(aa), {0})
        output = read(E/n/'stdout.txt')
        assert sha(output) == json.loads(rr)['stdout_sha256']
        result = read(OLD/'result.json')
        assert sha(result) == json.loads(output)['result_sha256'] == 'a2c8cd50e6dd7f3d681eae4307244c9149e22d12e65b9fff3804063673975bc4'
        ir = checked_file(OLD/'native104probe.llbc')
        assert ir == json.loads(result)['IR'] and ir['sha256'] == '1ab84d947a175f5c04313cfffba44f6cdb2fa50d952b8102c9fc3436d7547aa0'
        return dict(receipt_sha256=sha(rr), after_sha256=sha(aa), result_sha256=sha(result), IR=ir)

    if sys.argv[1] == 'prepare':
        assert not guarded(P/'active-tree.json').exists()
        guarded(W).mkdir(mode=0o700)
        for n in names:
            guarded(W/n).write_bytes(read(F/'inputs'/n))
        source_hashes = {n: sha(read(W/n)) for n in names}
        before = forecast()
        context = json.loads(read(CONTEXT))
        upstream = origin()
        for ref in [context['binary'], context['compressed_binary'], context['bash']]:
            assert checked_file(Path(ref['path'])) == ref
        assert sha_tool() == context['sha256sum']
        verify_tool_references(context['tool_invocations'])
        assert producer('toolchain097-build006', {0}) == context['tool_producer']
        assert producer('trait-matrix097001', {0}) == context['matrix_producer']
        archive = guarded(W/'input.llbc.gz')
        with archive.open('xb') as out:
            reference = compress_ir(io.BytesIO(read(OLD/'native104probe.llbc')), out,
                                    raw_limit=8*1024**2, compressed_limit=1024**2)
        guarded(W/'artifact.json').write_text(json.dumps(reference)+'\n')
        guarded(G).mkdir(mode=0o700)
        plan = dict(source_hashes=source_hashes, origin=upstream,
                    tool_context_sha256=sha(read(CONTEXT)), context=context,
                    archive=checked_file(archive), reference=reference, preflight=before,
                    scope='One-off strict actual-stdlib translation diagnostic. No generated proof, complete orchestration qualification, native/helper/Core or production acceptance.',
                    whole_product_complete=False)
        guarded(W/'plan.json').write_text(json.dumps(plan, indent=2)+'\n')
        guarded(binding).write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n')
        sync_retained([*[W/n for n in names], W/'artifact.json', archive, W/'plan.json', binding],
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
        for ref in [c['binary'], c['compressed_binary'], c['bash'], plan['archive']]:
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
            with seekable_ir(W/'input.llbc.gz', plan['reference']) as fd:
                with named_input(W, fd):
                    assert stat.S_ISREG(os.fstat(fd).st_mode) and os.fstat(fd).st_size == plan['reference']['raw_bytes']
                    seals = fcntl.F_SEAL_WRITE | fcntl.F_SEAL_GROW | fcntl.F_SEAL_SHRINK
                    assert fcntl.fcntl(fd, fcntl.F_GET_SEALS) & seals == seals
                    assert os.readlink(W/'behavior_core.llbc') == '/proc/self/fd/'+str(fd)
                    argv = prefix+['shell', '--offline', *c['roots'], '--command', BASH,
                        str(W/'core_ir097b_exec.sh'), str(fd), plan['reference']['raw_sha256'], SHA256SUM,
                        c['binary']['path'], '-backend', 'lean', '-warnings-as-errors', '-emit-json',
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
            guarded(W/'result.json').write_text(json.dumps(result, indent=2)+'\n')
            sync_retained([W/'result.json', *[Path(r['path']) for r in generated]], [W, G])
            print(json.dumps(dict(status=result['status'], result_sha256=sha(read(W/'result.json')),
                                 aeneas_exit_code=result.get('aeneas_exit_code'), whole_product_complete=False)))
    run_guarded(sources, action)


if __name__ == '__main__':
    main()
