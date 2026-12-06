"""Partial actual099 helper acquisition for local source proofs; whole Core gate remains required."""
import hashlib,json,os,shlex,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
W=P/'typing-extractions/nativehelper106001';C=P/'source-candidates/admission099ascii001'
ROOTS=['crate::decimal::ascii_decimal_unsigned','crate::decimal::ascii_decimal_parts']
NAMES=['helper106_extract.py','helper106_inspect.py','helper106_derive.py','helper106-expectations.json','helper106-extract-derivation.json','native_library104_inspect.py','ir_stream084.py','ir_endpoint084.py','native_command082.py','admission_native081.py','admission_batch082.py','core_iterator097_calls.py','ascii099-source-binding001.json']
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from phase_profile_logic import require_closed
from source_manifest import verify
from admission_native081 import checked_file,checked_tool,checked_subject
from admission_batch082 import run_guarded
from native_command082 import capture
from ir_endpoint084 import with_endpoint
from ir_stream084 import checked_reference
from retention_io068 import sync_retained
sha=lambda raw:hashlib.sha256(raw).hexdigest()

def main():
 mode=sys.argv[1];tools=json.loads(read(F/'inputs/tools.json'))
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists()
  W.mkdir(mode=0o700,parents=True,exist_ok=False)
  for name in NAMES:guarded(W/name).write_bytes(read(F/'inputs'/name))
  guarded(W/'source-before.json').write_text(json.dumps({name:sha(read(W/name)) for name in NAMES})+'\n')
  sync_retained([*[W/name for name in NAMES],W/'source-before.json'],[W,W.parent])
  allocation=select_allocation(F,'phase78');allocation_check(allocation)
  profile,digest=select_profile(F,'core-work10g75-data3792');gate=GateRunner37(profile_path=profile,expected_sha=digest,allocation_path=allocation);gate.control_paths=(F,)
  usage,free=observe(gate);growth=dict(cache_growth=128*1024**2,temporary_growth=8*1024**2,evidence_growth=384*1024,data_growth=384*1024);admit(gate.limits,usage,free,**growth)
  for run in ['ascii099-native001','irnamed084-native001','helper106-red001']:
   require_closed(json.loads(read(E/run/'receipt.json')),json.loads(read(E/(run+'-source-after.json'))),{0})
  native_receipt=json.loads(read(E/'ascii099-native001/receipt.json'))
  native_stdout=read(E/'ascii099-native001/stdout.txt');native_result=json.loads(read(P/'ascii099-native001/result.json'))
  assert sha(native_stdout)==native_receipt['stdout_sha256'] and json.loads(native_stdout)==native_result
  native_plan_raw=read(P/'ascii099-native001/plan.json')
  assert sha(native_plan_raw)==native_result['plan_sha256']
  native_plan=json.loads(native_plan_raw)
  assert native_plan['candidate_subject_sha256']==sha(read(C/'candidate-subject.json'))=='48ffd881c6f3df0db5bcbab9de54424b89c4fd8b593a7da46683bb3e3317ec75'
  assert native_result['cases']==202 and native_result['complete_original_stream_equal'] is True
  assert native_result['source_correspondence']=='unestablished' and native_result['whole_product_complete'] is False
  expected=json.loads(read(W/'helper106-expectations.json'))
  assert expected['source_mode']=='isolated_candidate_not_production'
  assert expected['candidate_subject_sha256']==native_plan['candidate_subject_sha256']
  assert expected['roots']==ROOTS
  red_receipt=json.loads(read(E/'helper106-red001/receipt.json'))
  red_stdout=read(E/'helper106-red001/stdout.txt');red_result=read(P/'helper106-red001/result.json')
  assert sha(red_stdout)==red_receipt['stdout_sha256'] and json.loads(red_stdout)==json.loads(red_result)
  assert json.loads(red_result)['status']=='actual099_helper_IR_rejects_missing_concrete_str_bodies'
  assert json.loads(red_result)['failures']==['Native104MissingStructured:as_bytes','Native104MissingStructured:is_char_boundary']
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  guarded(W/'candidate-subject.json').write_bytes(read(C/'candidate-subject.json'))
  for sub in ['target','charon-cache']:guarded(W/sub).mkdir(mode=0o700)
  wrapper=guarded(W/'host-tools');wrapper.mkdir();cc=guarded(wrapper/'cc')
  cc.write_text('#!/bin/sh\nexec '+shlex.quote(tools['native']['cc']['path'])+' "$@" -fuse-ld=bfd\n');cc.chmod(0o700)
  options=['--preset','aeneas','--sysroot','default','--error-on-warnings','--mir','promoted','--include','core::str','--include','core::num']
  assert options==expected['charon_options']
  charon=[tools['analysis']['charon']['path'],'cargo',*options,*[arg for root in ROOTS for arg in ['--start-from',root]],'--dest-file',str(W/'behavior_core.llbc'),'--',
   '--manifest-path',str(C/'Cargo.toml'),'--package','behavior-core','--lib','--locked','--offline']
  protected=native_plan['protected_libraries']
  for ref in protected:assert checked_file(Path(ref['path']))==ref
  plan=dict(protected_libraries=protected,format='core038.actual-helper-str106-plan.v1',native_baseline=quality['files_manifest'],source_hashes={name:sha(read(W/name)) for name in NAMES},
   candidate_subject_sha256=sha(read(W/'candidate-subject.json')),wrapper_sha256=sha(read(cc)),charon=charon,
   config=dict(charon_options=options,roots=ROOTS),tools=tools['analysis'],native_linker=tools['native']['cc'],
   native_producer_refs=[checked_file(E/'ascii099-native001/receipt.json'),checked_file(E/'ascii099-native001-source-after.json'),checked_file(P/'ascii099-native001/result.json'),checked_file(E/'ascii099-native001/stdout.txt'),checked_file(P/'ascii099-native001/plan.json')],
   raw_max_bytes=256*1024**2,compressed_max_bytes=32*1024**2,worker_address_space_bytes=8*1024**3,consumer_address_space_bytes=4*1024**3,
   preflight=dict(usage=usage,free=free,projection=growth),whole_product_complete=False)
  plan['native_producer_refs'] += [checked_file(E/'helper106-red001/receipt.json'),checked_file(E/'helper106-red001-source-after.json'),checked_file(P/'helper106-red001/result.json'),checked_file(E/'helper106-red001/stdout.txt')]
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');guarded(F/'inputs/helper106-extract-binding001.json').write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n')
  sync_retained([W/'plan.json',W/'candidate-subject.json',cc,*[W/name for name in NAMES]],[W,wrapper]);print('Actual099 ASCII helper leaf acquisition prepared; whole-root gate remains failed/open.');return
 binding=json.loads(read(F/'inputs/helper106-extract-binding001.json'));assert sha(read(W/'plan.json'))==binding['plan_sha256'];plan=json.loads(read(W/'plan.json'))
 if mode!='run':raise ValueError('AdmissionStreamMode')
 for key in ['charon','charon-driver','cargo','rustc']:checked_tool(plan['tools'][key])
 checked_tool(plan['native_linker'])
 env={**os.environ,**tools['analysis_environment'],'CARGO_HOME':str(P/'cargo-home'),'CARGO_TARGET_DIR':str(W/'target'),
  'CHARON_CACHE_DIR':str(W/'charon-cache'),'TMPDIR':str(P/'tmp'),'CARGO_PROFILE_DEV_OPT_LEVEL':'1',
  'CARGO_PROFILE_DEV_DEBUG_ASSERTIONS':'true','CARGO_PROFILE_DEV_OVERFLOW_CHECKS':'true'}
 env['PATH']=str(W/'host-tools')+os.pathsep+env['PATH'];env['RUSTFLAGS']=env.get('RUSTFLAGS','')+' -C linker-flavor=gcc -C link-arg=-fuse-ld=bfd --cfg core038_analysis --check-cfg=cfg(core038_analysis)'
 guarded(W/'analysis-environment.json').write_text(json.dumps({key:env[key] for key in sorted(set(tools['analysis_environment'])|{'CARGO_HOME','CARGO_TARGET_DIR','CHARON_CACHE_DIR','TMPDIR','CARGO_PROFILE_DEV_OPT_LEVEL','CARGO_PROFILE_DEV_DEBUG_ASSERTIONS','CARGO_PROFILE_DEV_OVERFLOW_CHECKS','PATH','RUSTFLAGS'})})+'\n')
 def sources():
  assert sha(read(W/'plan.json'))==binding['plan_sha256']
  for name,digest in plan['source_hashes'].items():assert sha(read(W/name))==sha(read(F/'inputs'/name))==digest
  for ref in [*plan['native_producer_refs'],*plan['protected_libraries']]:assert checked_file(Path(ref['path']))==ref
  subject=checked_subject(read(W/'candidate-subject.json'),read(C/'candidate-subject.json'),plan['candidate_subject_sha256'])
  assert plan['candidate_subject_sha256']==json.loads(read(W/'ascii099-source-binding001.json'))['candidate_subject_sha256']
  assert plan['candidate_subject_sha256']=='48ffd881c6f3df0db5bcbab9de54424b89c4fd8b593a7da46683bb3e3317ec75'
  for row in subject['files']:assert sha(read(C/row['path']))==row['candidate_sha256']
  assert sha(read(W/'host-tools/cc'))==plan['wrapper_sha256'];verify(R,E,plan['native_baseline'])
 def action():
  completed=[];artifact_identity=None;artifact_raw=None;body_closure_identity=None;inspector_command_identity=None
  subject=json.loads(read(W/'candidate-subject.json'))
  producer=dict(format='core038.actual-helper-str106-subject.v1',config=plan['config'],source_root=str(C),source_mode='isolated_candidate_not_production',
   source_bindings=[dict(path=row['path'],sha256=row['candidate_sha256']) for row in subject['files']],plan_sha256=binding['plan_sha256'],whole_product_complete=False)
  guarded(W/'subject.json').write_text(json.dumps(producer,sort_keys=True)+'\n')
  try:
   smoke=guarded(W/'link-smoke.rs');smoke.write_text('fn main() {}\n')
   capture(W,'link-smoke',[tools['analysis']['rustc']['path'],str(smoke),'--crate-name','core038_stream_smoke','-C','linker='+str(W/'host-tools/cc'),'-o',str(W/'link-smoke')],env,expected={0},timeout=60)
   completed.append('link-smoke');fifo=guarded(W/'behavior_core.llbc');os.mkfifo(fifo,0o600)
   command=lambda:capture(W,'charon',plan['charon'],env,expected={0},timeout=600,file_limit_bytes=64*1024**2)
   with_endpoint(W,'encoder','encode',fifo,W/'behavior_core.llbc.gz',W/'artifact.json',env,command)
   fifo.unlink();completed.append('charon')
   reference=json.loads(read(W/'artifact.json'));checked_reference(reference)
   assert reference['raw_max_bytes']==plan['raw_max_bytes'] and reference['compressed_max_bytes']==plan['compressed_max_bytes'] and reference['raw_bytes']>0
   artifact_raw=read(W/'artifact.json');artifact_identity=checked_file(W/'behavior_core.llbc.gz',32*1024**2)
   assert (artifact_identity['bytes'],artifact_identity['sha256'])==(reference['compressed_bytes'],reference['compressed_sha256'])
   inspection=capture(W,'inspector',[sys.executable,'-B',str(F/'inputs/helper106_inspect.py'),str(W)],env,expected={0},timeout=180)
   inspector_command_identity=checked_file(W/'inspector.command.json')
   inspector_command=json.loads(read(W/'inspector.command.json'))
   assert sha(inspection[1])==inspector_command['streams']['stdout']['sha256']
   body_closure_identity=json.loads(inspection[1])['body_closure']
   assert body_closure_identity==checked_file(W/'body-closure.json')
   completed.append('inspector')
  finally:
   if artifact_identity is not None:
    assert checked_file(W/'behavior_core.llbc.gz',32*1024**2)==artifact_identity and read(W/'artifact.json')==artifact_raw
   if body_closure_identity is not None:assert checked_file(W/'body-closure.json')==body_closure_identity
   if inspector_command_identity is not None:assert checked_file(W/'inspector.command.json')==inspector_command_identity
   result=dict(body_closure=body_closure_identity,inspector_command=inspector_command_identity,format='core038.actual-helper-str106-result.v1',completed=completed,charon_succeeded='charon' in completed,
    inspection_succeeded='inspector' in completed,aeneas_status='not_run_separate_step_required',
    artifact=artifact_identity,proof_status='not_checked',native_correspondence='unestablished',whole_product_complete=False)
   guarded(W/'result.json').write_text(json.dumps(result,indent=2)+'\n');sync_retained([W/'result.json',*[Path(r['path']) for r in [body_closure_identity,inspector_command_identity] if r is not None]],[W]);print(json.dumps(result))
  assert completed==['link-smoke','charon','inspector']
 run_guarded(sources,action)
if __name__=='__main__':main()
