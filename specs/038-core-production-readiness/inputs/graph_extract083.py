"""Bounded actual graph diagnostic; full admission/proofs remain required."""
import hashlib
import json
import os
import resource
import sys
from pathlib import Path

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
W = P / 'typing-extractions/graph083references003'
C = P / 'source-candidates/admission083closures001'
OWNER = 'crates/behavior-core/src/admit/graph.rs'
ROOT = 'crate::admit::graph::references'
NAMES = ['graph_extract083.py', 'graph_closure083.py', 'native_command082.py', 'admission_native081.py', 'admission_batch082.py']
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, GateRunner37, allocation_check
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from phase_profile_logic import require_closed
from admission_native081 import checked_file, checked_tool, checked_subject
from admission_batch082 import run_guarded
from native_command082 import capture
from source_manifest import verify
from graph_closure083 import inspect_graph
from retention_io068 import sync_retained


def sha(raw): return hashlib.sha256(raw).hexdigest()


def main():
    mode = sys.argv[1]
    tools = json.loads(read(F / 'inputs/tools.json'))
    if mode == 'prepare':
        assert not guarded(P / 'active-tree.json').exists()
        allocation = select_allocation(F, 'phase59'); allocation_check(allocation)
        profile,digest = select_profile(F, 'data-reserve3824')
        gate = GateRunner37(profile_path=profile, expected_sha=digest, allocation_path=allocation)
        gate.control_paths = (F,)
        usage,free = observe(gate)
        growth = dict(cache_growth=64*1024**2,temporary_growth=8*1024**2,
                      evidence_growth=384*1024,data_growth=384*1024)
        admit(gate.limits,usage,free,**growth)
        require_closed(json.loads(read(E / 'closure083-native003/receipt.json')),
                       json.loads(read(E / 'closure083-native003-source-after.json')), {0})
        native = json.loads(read(P / 'closure083-native003/result.json'))
        assert native['cases'] == 202 and native['complete_original_stream_equal'] is True
        quality = json.loads(read(E / 'current-native-quality-022.json'))
        verify(R,E,quality['files_manifest'])
        W.mkdir(mode=0o700,parents=True,exist_ok=False)
        for name in NAMES:
            guarded(W / name).write_bytes(read(F / 'inputs' / name))
        guarded(W / 'candidate-subject.json').write_bytes(read(C / 'candidate-subject.json'))
        wrapper = guarded(W / 'host-tools'); wrapper.mkdir()
        cc = guarded(wrapper / 'cc')
        cc.write_text('#!/bin/sh\nexec ' + json.dumps(tools['native']['cc']['path']) + ' "$@" -fuse-ld=bfd\n')
        cc.chmod(0o700)
        llbc = W / 'behavior_core.llbc'
        charon = [tools['analysis']['charon']['path'],'cargo','--preset','aeneas','--sysroot','default',
            '--error-on-warnings','--mir','promoted','--start-from',ROOT,'--dest-file',str(llbc),'--',
            '--manifest-path',str(C / 'Cargo.toml'),'--package','behavior-core','--lib','--locked','--offline']
        aeneas = [tools['analysis']['aeneas']['path'],'-backend','lean','-warnings-as-errors',
            '-emit-json','-strict-joins','-split-files','-gen-lib-entry','-dest',str(W/'generated'),str(llbc)]
        plan = dict(format='core038.graph-extraction083-plan.v1',root=ROOT,owner=OWNER,
            native_baseline=quality['files_manifest'],candidate_subject_sha256=sha(read(W/'candidate-subject.json')),
            source_hashes={name:sha(read(W/name)) for name in NAMES},
            tools=tools['analysis'],native_linker=tools['native']['cc'],
            wrapper_sha256=sha(read(cc)),charon=charon,aeneas=aeneas,
            ir_max_bytes=16*1024**2,compiler_file_max_bytes=64*1024**2,analysis_address_space_bytes=4*1024**3,
            preflight=dict(usage=usage,free=free,projection=growth),
            scope='Component diagnostic, genuine preset/checks/default dependency policy; full admission and proof acceptance remain required.',
            whole_product_complete=False)
        guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
        guarded(F/'inputs/graph-extraction083-binding003.json').write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n')
        sync_retained([W/'plan.json',W/'candidate-subject.json',cc,*[W/name for name in NAMES]],[W,wrapper])
        print('Graph083 preparation complete.')
        return
    binding = json.loads(read(F / 'inputs/graph-extraction083-binding003.json'))
    assert sha(read(W/'plan.json')) == binding['plan_sha256']
    plan = json.loads(read(W/'plan.json'))
    if mode == 'inspect':
        resource.setrlimit(resource.RLIMIT_AS,(plan['analysis_address_space_bytes'],)*2)
        resource.setrlimit(resource.RLIMIT_CPU,(60,60))
        artifact = checked_file(W/'behavior_core.llbc',plan['ir_max_bytes'])
        subject = json.loads(read(W/'candidate-subject.json'))
        files = {row['path']:read(C/row['path']) for row in subject['files']}
        result = inspect_graph(json.loads(read(W/'behavior_core.llbc')),files,ROOT,OWNER)
        result['artifact'] = artifact
        guarded(W/'body-closure.json').write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(dict(local_structured_bodies=result['local_structured_bodies'],source_files=len(result['source_files']))))
        return
    if mode == 'aeneas':
        resource.setrlimit(resource.RLIMIT_AS,(plan['analysis_address_space_bytes'],)*2)
        os.execv(plan['aeneas'][0],plan['aeneas'])
    if mode != 'run': raise ValueError('GraphExtractionMode')
    for key in ['charon','charon-driver','aeneas','cargo','rustc']:
        checked_tool(plan['tools'][key])
    checked_tool(plan['native_linker'])
    env = {**os.environ, **tools['analysis_environment'], 'CARGO_HOME':str(P/'cargo-home'),
        'CARGO_TARGET_DIR':str(P/'typing-target'), 'CHARON_CACHE_DIR':str(P/'typing-charon-cache'),
        'TMPDIR':str(P/'tmp'), 'CARGO_PROFILE_DEV_OPT_LEVEL':'1', 'CARGO_PROFILE_DEV_DEBUG_ASSERTIONS':'true',
        'CARGO_PROFILE_DEV_OVERFLOW_CHECKS':'true'}
    env['PATH'] = str(W/'host-tools') + os.pathsep + env['PATH']
    env['RUSTFLAGS'] = env.get('RUSTFLAGS','') + ' -C linker-flavor=gcc -C link-arg=-fuse-ld=bfd --cfg core038_analysis --check-cfg=cfg(core038_analysis)'
    guarded(W/'analysis-environment.json').write_text(json.dumps({key:env[key] for key in
        sorted(set(tools['analysis_environment'])|{'CARGO_HOME','CARGO_TARGET_DIR','CHARON_CACHE_DIR','TMPDIR',
            'CARGO_PROFILE_DEV_OPT_LEVEL','CARGO_PROFILE_DEV_DEBUG_ASSERTIONS','CARGO_PROFILE_DEV_OVERFLOW_CHECKS','PATH','RUSTFLAGS'})})+'\n')
    def sources():
        assert sha(read(W/'plan.json')) == binding['plan_sha256']
        for name,digest in plan['source_hashes'].items():
            assert sha(read(W/name)) == sha(read(F/'inputs'/name)) == digest
        subject = checked_subject(read(W/'candidate-subject.json'),read(C/'candidate-subject.json'),plan['candidate_subject_sha256'])
        for row in subject['files']:
            assert sha(read(C/row['path'])) == row['candidate_sha256']
        assert sha(read(W/'host-tools/cc')) == plan['wrapper_sha256']
        verify(R,E,plan['native_baseline'])
    def action():
        completed=[]
        try:
            smoke = guarded(W/'link-smoke.rs'); smoke.write_text('fn main() {}\n')
            capture(W,'link-smoke',[tools['analysis']['rustc']['path'],str(smoke),
                '--crate-name','core038_graph_smoke','-C','linker='+str(W/'host-tools/cc'),'-o',str(W/'link-smoke')],env,expected={0},timeout=60)
            completed.append('link-smoke')
            capture(W,'charon',plan['charon'],env,expected={0},timeout=600,
                max_bytes=plan['ir_max_bytes'],file_limit_bytes=plan['compiler_file_max_bytes'])
            completed.append('charon')
            capture(W,'inspector',[sys.executable,'-B',str(F/'inputs/graph_extract083.py'),'inspect'],env,expected={0},timeout=90)
            completed.append('inspector')
            guarded(W/'generated').mkdir()
            capture(W,'aeneas',[sys.executable,'-B',str(F/'inputs/graph_extract083.py'),'aeneas'],env,expected={0},timeout=180)
            completed.append('aeneas')
        finally:
            result=dict(format='core038.graph-extraction083-result.v1',completed=completed,
                charon_succeeded='charon' in completed,inspection_succeeded='inspector' in completed,
                aeneas_succeeded='aeneas' in completed,proof_status='not_checked',
                native_correspondence='unestablished',whole_product_complete=False)
            guarded(W/'result.json').write_text(json.dumps(result,indent=2)+'\n')
            sync_retained([W/'result.json'],[W])
            print(json.dumps(result))
    run_guarded(sources,action)


if __name__ == '__main__': main()
