"""Complete actual084 admission graph with bounded compressed/seekable-memory IO."""
import hashlib,json,os,resource,subprocess,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
W=P/'typing-extractions/admission089stream001';C=P/'source-candidates/admission089callbacks001'
ROOT='crate::admit::admit_wire'
NAMES=['admission_stream089.py','admission_stream_inspect089.py','ir_stream084.py','ir_endpoint084.py','ir_seekable084.py','native_command082.py','admission_native081.py','admission_batch082.py']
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
from ir_seekable084 import seekable_ir,named_input
from retention_io068 import sync_retained
sha=lambda raw:hashlib.sha256(raw).hexdigest()

def main():
 mode=sys.argv[1];tools=json.loads(read(F/'inputs/tools.json'))
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists()
  allocation=select_allocation(F,'phase61');allocation_check(allocation)
  profile,digest=select_profile(F,'data-reserve3824');gate=GateRunner37(profile_path=profile,expected_sha=digest,allocation_path=allocation);gate.control_paths=(F,)
  usage,free=observe(gate);growth=dict(cache_growth=96*1024**2,temporary_growth=32*1024**2,evidence_growth=384*1024,data_growth=384*1024);admit(gate.limits,usage,free,**growth)
  for run in ['callback089-native001','irnamed084-native001']:
   require_closed(json.loads(read(E/run/'receipt.json')),json.loads(read(E/(run+'-source-after.json'))),{0})
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  W.mkdir(mode=0o700,parents=True,exist_ok=False)
  for name in NAMES:guarded(W/name).write_bytes(read(F/'inputs'/name))
  guarded(W/'candidate-subject.json').write_bytes(read(C/'candidate-subject.json'))
  wrapper=guarded(W/'host-tools');wrapper.mkdir();cc=guarded(wrapper/'cc')
  cc.write_text('#!/bin/sh\nexec '+json.dumps(tools['native']['cc']['path'])+' "$@" -fuse-ld=bfd\n');cc.chmod(0o700)
  options=['--preset','aeneas','--sysroot','default','--error-on-warnings','--mir','promoted']
  charon=[tools['analysis']['charon']['path'],'cargo',*options,'--start-from',ROOT,'--dest-file',str(W/'behavior_core.llbc'),'--',
   '--manifest-path',str(C/'Cargo.toml'),'--package','behavior-core','--lib','--locked','--offline']
  aeneas=[tools['analysis']['aeneas']['path'],'-backend','lean','-warnings-as-errors','-emit-json','-strict-joins','-split-files','-gen-lib-entry','-dest',str(W/'generated'),'@live-sealed-memory']
  plan=dict(format='core038.complete-admission-stream089-plan.v1',native_baseline=quality['files_manifest'],source_hashes={name:sha(read(W/name)) for name in NAMES},
   candidate_subject_sha256=sha(read(W/'candidate-subject.json')),wrapper_sha256=sha(read(cc)),charon=charon,aeneas=aeneas,
   config=dict(charon_options=options),tools=tools['analysis'],native_linker=tools['native']['cc'],
   raw_max_bytes=256*1024**2,compressed_max_bytes=32*1024**2,worker_address_space_bytes=8*1024**3,consumer_address_space_bytes=4*1024**3,
   preflight=dict(usage=usage,free=free,projection=growth),whole_product_complete=False)
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');guarded(F/'inputs/admission-stream089-binding001.json').write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n')
  sync_retained([W/'plan.json',W/'candidate-subject.json',cc,*[W/name for name in NAMES]],[W,wrapper]);print('Complete086 stream preparation complete.');return
 binding=json.loads(read(F/'inputs/admission-stream089-binding001.json'));assert sha(read(W/'plan.json'))==binding['plan_sha256'];plan=json.loads(read(W/'plan.json'))
 if mode=='aeneas-exec':
  import fcntl,stat
  descriptor=int(sys.argv[2]);reference=json.loads(read(W/'artifact.json'))
  assert stat.S_ISREG(os.fstat(descriptor).st_mode) and os.fstat(descriptor).st_size==reference['raw_bytes']
  seals=fcntl.F_SEAL_WRITE|fcntl.F_SEAL_GROW|fcntl.F_SEAL_SHRINK
  assert fcntl.fcntl(descriptor,fcntl.F_GET_SEALS)&seals==seals
  args=list(plan['aeneas']);args[-1]=str(W/'behavior_core.llbc')
  assert os.readlink(args[-1])=='/proc/self/fd/'+str(descriptor)
  resource.setrlimit(resource.RLIMIT_AS,(plan['consumer_address_space_bytes'],)*2);os.execv(args[0],args)
 if mode!='run':raise ValueError('AdmissionStreamMode')
 for key in ['charon','charon-driver','aeneas','cargo','rustc']:checked_tool(plan['tools'][key])
 checked_tool(plan['native_linker'])
 env={**os.environ,**tools['analysis_environment'],'CARGO_HOME':str(P/'cargo-home'),'CARGO_TARGET_DIR':str(P/'typing-target'),
  'CHARON_CACHE_DIR':str(P/'typing-charon-cache'),'TMPDIR':str(P/'tmp'),'CARGO_PROFILE_DEV_OPT_LEVEL':'1',
  'CARGO_PROFILE_DEV_DEBUG_ASSERTIONS':'true','CARGO_PROFILE_DEV_OVERFLOW_CHECKS':'true'}
 env['PATH']=str(W/'host-tools')+os.pathsep+env['PATH'];env['RUSTFLAGS']=env.get('RUSTFLAGS','')+' -C linker-flavor=gcc -C link-arg=-fuse-ld=bfd --cfg core038_analysis --check-cfg=cfg(core038_analysis)'
 guarded(W/'analysis-environment.json').write_text(json.dumps({key:env[key] for key in sorted(set(tools['analysis_environment'])|{'CARGO_HOME','CARGO_TARGET_DIR','CHARON_CACHE_DIR','TMPDIR','CARGO_PROFILE_DEV_OPT_LEVEL','CARGO_PROFILE_DEV_DEBUG_ASSERTIONS','CARGO_PROFILE_DEV_OVERFLOW_CHECKS','PATH','RUSTFLAGS'})})+'\n')
 def sources():
  assert sha(read(W/'plan.json'))==binding['plan_sha256']
  for name,digest in plan['source_hashes'].items():assert sha(read(W/name))==sha(read(F/'inputs'/name))==digest
  subject=checked_subject(read(W/'candidate-subject.json'),read(C/'candidate-subject.json'),plan['candidate_subject_sha256'])
  for row in subject['files']:assert sha(read(C/row['path']))==row['candidate_sha256']
  assert sha(read(W/'host-tools/cc'))==plan['wrapper_sha256'];verify(R,E,plan['native_baseline'])
 def action():
  completed=[];aeneas_code=None;artifact_identity=None;artifact_raw=None
  subject=json.loads(read(W/'candidate-subject.json'))
  producer=dict(format='core038.admission-stream089-subject.v1',config=plan['config'],source_root=str(C),source_mode='isolated_candidate_not_production',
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
   capture(W,'inspector',[sys.executable,'-B',str(F/'inputs/admission_stream_inspect089.py'),str(W)],env,expected={0},timeout=180);completed.append('inspector')
   guarded(W/'generated').mkdir()
   with seekable_ir(W/'behavior_core.llbc.gz',reference) as descriptor,named_input(W,descriptor) as alias:
    def spawn(*args,**kwargs):return subprocess.run(*args,pass_fds=(descriptor,),**kwargs)
    observed=capture(W,'aeneas',[sys.executable,'-B',str(F/'inputs/admission_stream089.py'),'aeneas-exec',str(descriptor)],env,expected={0,1,2},timeout=600,spawn=spawn)
    aeneas_code=observed[0]
   completed.append('aeneas-attempt')
  finally:
   if artifact_identity is not None:
    assert checked_file(W/'behavior_core.llbc.gz',32*1024**2)==artifact_identity and read(W/'artifact.json')==artifact_raw
   result=dict(format='core038.complete-admission-stream089-result.v1',completed=completed,charon_succeeded='charon' in completed,
    inspection_succeeded='inspector' in completed,aeneas_exit_code=aeneas_code,aeneas_succeeded=aeneas_code==0,
    artifact=artifact_identity,proof_status='not_checked',native_correspondence='unestablished',whole_product_complete=False)
   guarded(W/'result.json').write_text(json.dumps(result,indent=2)+'\n');sync_retained([W/'result.json'],[W]);print(json.dumps(result))
  if aeneas_code!=0:raise SystemExit(1)
 run_guarded(sources,action)
if __name__=='__main__':main()
