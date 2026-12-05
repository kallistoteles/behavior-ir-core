"""Real named sealed-memory consumer compatibility; no new Core proof claim."""
import hashlib,json,os,resource,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
W=P/'typing-extractions/irnamed084001';GOLD=P/'typing-extractions/graph083references003'
NAMES=['ir_named_consumer084.py','ir_stream084.py','native_command082.py','admission_native081.py','admission_batch082.py','ir_seekable084.py']
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from phase_profile_logic import require_closed
from source_manifest import verify
from admission_native081 import checked_file,checked_tool
from admission_batch082 import run_guarded
from native_command082 import capture
from ir_stream084 import compress_ir
from ir_seekable084 import seekable_ir,named_input
import subprocess
from retention_io068 import sync_retained
sha=lambda raw:hashlib.sha256(raw).hexdigest()

def main():
 mode=sys.argv[1];tools=json.loads(read(F/'inputs/tools.json'))
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists()
  allocation=select_allocation(F,'phase59');allocation_check(allocation)
  profile,digest=select_profile(F,'data-reserve3824');gate=GateRunner37(profile_path=profile,expected_sha=digest,allocation_path=allocation);gate.control_paths=(F,)
  usage,free=observe(gate);growth=dict(cache_growth=8*1024**2,temporary_growth=0,evidence_growth=384*1024,data_growth=384*1024);admit(gate.limits,usage,free,**growth)
  require_closed(json.loads(read(E/'loop084-native001/receipt.json')),json.loads(read(E/'loop084-native001-source-after.json')),{0})
  original=json.loads(read(E/'reference-translation-083.json'))['artifact'];assert checked_file(GOLD/'behavior_core.llbc',2*1024**2)==original
  W.mkdir(mode=0o700,parents=True,exist_ok=False)
  for name in NAMES:guarded(W/name).write_bytes(read(F/'inputs'/name))
  with guarded(GOLD/'behavior_core.llbc').open('rb') as source,guarded(W/'behavior_core.llbc.gz').open('xb') as output:
   reference=compress_ir(source,output,raw_limit=2*1024**2,compressed_limit=2*1024**2);output.flush();os.fsync(output.fileno())
  assert (reference['raw_bytes'],reference['raw_sha256'])==(original['bytes'],original['sha256'])
  guarded(W/'artifact.json').write_text(json.dumps(reference)+'\n')
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  aeneas=[tools['analysis']['aeneas']['path'],'-backend','lean','-warnings-as-errors','-emit-json','-strict-joins','-split-files','-gen-lib-entry','-dest',str(W/'generated'),'@leased-memory-fd']
  generated=[checked_file(GOLD/'generated'/name) for name in ['Types.lean','TypesExternal_Template.lean','Funs.lean','FunsExternal_Template.lean','BehaviorCore.lean','translation.json']]
  plan=dict(format='core038.ir-named-consumer084-plan.v1',source_hashes={name:sha(read(W/name)) for name in NAMES},
   metadata_sha256=sha(read(W/'artifact.json')),compressed=checked_file(W/'behavior_core.llbc.gz',2*1024**2),original=original,generated=generated,aeneas=aeneas,
   native_baseline=quality['files_manifest'],preflight=dict(usage=usage,free=free,projection=growth),whole_product_complete=False)
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');guarded(F/'inputs/ir-named084-binding001.json').write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n')
  sync_retained([W/'plan.json',W/'artifact.json',W/'behavior_core.llbc.gz',*[W/name for name in NAMES]],[W]);print('Pinned consumer084 preparation complete.');return
 binding=json.loads(read(F/'inputs/ir-named084-binding001.json'));assert sha(read(W/'plan.json'))==binding['plan_sha256'];plan=json.loads(read(W/'plan.json'))
 if mode=='aeneas-exec':
  import fcntl,stat
  descriptor=int(sys.argv[2]);reference=json.loads(read(W/'artifact.json'))
  assert stat.S_ISREG(os.fstat(descriptor).st_mode) and os.fstat(descriptor).st_size==reference['raw_bytes']
  required=fcntl.F_SEAL_WRITE|fcntl.F_SEAL_GROW|fcntl.F_SEAL_SHRINK
  assert fcntl.fcntl(descriptor,fcntl.F_GET_SEALS)&required==required
  args=list(plan['aeneas']);args[-1]=str(W/'behavior_core.llbc')
  assert os.readlink(args[-1])=='/proc/self/fd/'+str(descriptor)
  resource.setrlimit(resource.RLIMIT_AS,(4*1024**3,)*2);os.execv(args[0],args)
 if mode!='run':raise ValueError('IRConsumerMode')
 checked_tool(tools['analysis']['aeneas'])
 env={**os.environ,**tools['analysis_environment']}
 def sources():
  assert sha(read(W/'plan.json'))==binding['plan_sha256']
  for name,digest in plan['source_hashes'].items():assert sha(read(W/name))==sha(read(F/'inputs'/name))==digest
  assert sha(read(W/'artifact.json'))==plan['metadata_sha256']
  assert checked_file(W/'behavior_core.llbc.gz',2*1024**2)==plan['compressed']
  assert checked_file(GOLD/'behavior_core.llbc',2*1024**2)==plan['original']
  for row in plan['generated']:assert checked_file(Path(row['path']))==row
  verify(R,E,plan['native_baseline'])
 def action():
  guarded(W/'generated').mkdir()
  reference=json.loads(read(W/'artifact.json'))
  with seekable_ir(W/'behavior_core.llbc.gz',reference) as descriptor,named_input(W,descriptor) as alias:
   def spawn(*args,**kwargs):
    return subprocess.run(*args,pass_fds=(descriptor,),**kwargs)
   capture(W,'aeneas',[sys.executable,'-B',str(F/'inputs/ir_named_consumer084.py'),'aeneas-exec',str(descriptor)],env,expected={0},timeout=180,spawn=spawn)
  outputs=[]
  for row in plan['generated']:
   output=checked_file(W/'generated'/Path(row['path']).name)
   assert (output['bytes'],output['sha256'])==(row['bytes'],row['sha256'])
   outputs.append(output)
  result=dict(format='core038.ir-named-consumer084-result.v1',complete_generated_bytes_equal=True,complete_raw_bytes_verified=True,
   original_raw=plan['original'],generated=outputs,scope='Actual pinned Aeneas sealed seekable-memory input compatibility only. No new Core source/kernel/native proof or changed library assumptions.',whole_product_complete=False)
  guarded(W/'result.json').write_text(json.dumps(result,indent=2)+'\n');sync_retained([W/'result.json'],[W]);print(json.dumps(result))
 run_guarded(sources,action)
if __name__=='__main__':main()
