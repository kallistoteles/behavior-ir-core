"""Observe the missing map interface against the unchanged pinned library first."""
import hashlib,json,os,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');W=P/'stdlib092-model-red003';ORIGIN=P/'stdmap091-proof-reused001'
NAMES=['stdmap_model_red092.py','stdmap_model092.lean','stdmap_proof_reused091.py','evaluation-dispatch-foundations071.json','native_command082.py','admission_native081.py','admission_batch082.py']
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from phase_profile_logic import require_closed
from source_manifest import verify
from admission_batch082 import run_guarded
from native_command082 import capture
from retention_io068 import sync_retained
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
 mode=sys.argv[1]
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists();guarded(W).mkdir(mode=0o700,exist_ok=False)
  for n in NAMES:guarded(W/n).write_bytes(read(F/'inputs'/n))
  guarded(W/'source-before.json').write_text(json.dumps({n:sha(read(W/n)) for n in NAMES})+'\n');sync_retained([W/n for n in NAMES]+[W/'source-before.json'],[W])
  a=select_allocation(F,'phase63');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
  u,f=observe(g);growth=dict(cache_growth=8*1024**2,temporary_growth=8*1024**2,evidence_growth=384*1024,data_growth=384*1024);admit(g.limits,u,f,**growth)
  require_closed(json.loads(read(E/'stdmap092-construct001/receipt.json')),json.loads(read(E/'stdmap092-construct001-source-after.json')),{1})
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  from stdmap_proof_reused091 import manifest_rows
  raw=read(ORIGIN/'library-manifest.json');m=manifest_rows(raw)
  guarded(W/'imports').mkdir();files=[]
  for row in m['entries']:
   source=guarded(ORIGIN/'imports'/row['path']);b=read(source);assert (len(b),sha(b))==(row['bytes'],row['sha256']);target=guarded(W/'imports'/row['path']);target.parent.mkdir(mode=0o700,parents=True,exist_ok=True);os.link(source,target);files.append(target)
  guarded(W/'compiled').mkdir();guarded(W/'project').mkdir();guarded(W/'project/StdMapModel092.lean').write_bytes(read(W/'stdmap_model092.lean'));guarded(W/'library-manifest.json').write_bytes(raw)
  original=read(P/'iterator090-toolsource001/Iter.lean');assert sha(original)=='f968c0305dd322b2b4b6ea949dfd6176800c090b6274a5d4a011d5396f696a47';guarded(W/'Iter-before.lean').write_bytes(original)
  plan=dict(source_hashes={n:sha(read(W/n)) for n in NAMES},library_manifest_sha256=sha(raw),native_baseline=quality['files_manifest'],preflight=dict(usage=u,free=f,projection=growth),scope='Actual old library compilation must reject missing map interface before private model implementation. No kernel/native/full-orchestration acceptance.',whole_product_complete=False);guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');guarded(F/'inputs/stdmap-model-red092-binding003.json').write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n');sync_retained([W/'plan.json',W/'project/StdMapModel092.lean',W/'library-manifest.json',W/'Iter-before.lean',*files],[W,W/'project',W/'imports',W/'compiled']);print('Prepared original-library missing-interface control.');return
 if mode!='run':raise ValueError('StdMapModelRedMode')
 binding=json.loads(read(F/'inputs/stdmap-model-red092-binding003.json'));assert sha(read(W/'plan.json'))==binding['plan_sha256'];plan=json.loads(read(W/'plan.json'))
 from model_gate import tools
 from nonpos_lean_probe_v2 import dependency_library_paths
 from stdmap_proof_reused091 import manifest_rows
 config=tools();backend=Path(json.loads(read(F/'inputs/tools.json'))['backend']);env={**os.environ,**config['environment'],'LEAN_PATH':os.pathsep.join(map(str,[W/'compiled',W/'imports',*dependency_library_paths(backend)])),'LEAN_NUM_THREADS':'1','MALLOC_ARENA_MAX':'2','TMPDIR':str(P/'tmp')};env.pop('LD_PRELOAD',None)
 def sources():
  assert sha(read(W/'plan.json'))==binding['plan_sha256']
  for n,d in plan['source_hashes'].items():assert sha(read(W/n))==sha(read(F/'inputs'/n))==d
  assert read(W/'project/StdMapModel092.lean')==read(W/'stdmap_model092.lean') and sha(read(W/'Iter-before.lean'))=='f968c0305dd322b2b4b6ea949dfd6176800c090b6274a5d4a011d5396f696a47'
  raw=read(W/'library-manifest.json');assert sha(raw)==plan['library_manifest_sha256'];m=manifest_rows(raw)
  for row in m['entries']:
   b=read(W/'imports'/row['path']);assert (len(b),sha(b))==(row['bytes'],row['sha256'])
  verify(R,E,plan['native_baseline'])
 def action():
  code,out,err=capture(W,'lean-red',[str(Path(config['sdk'])/'bin/lean'),'-j1','-M4096','-R',str(W/'project'),'-o',str(W/'compiled/StdMapModel092.olean'),str(W/'project/StdMapModel092.lean')],env,expected={1},timeout=120,max_bytes=8*1024**2,file_limit_bytes=8*1024**2)
  message=out+err;assert b'map' in message and (b'Invalid field' in message or b'Unknown constant' in message) and b'unknown module prefix' not in message
  result=dict(status='observed_missing_interface_red',compile_exit=code,source_sha256=sha(read(W/'project/StdMapModel092.lean')),scope=plan['scope'],whole_product_complete=False);guarded(W/'result.json').write_text(json.dumps(result,indent=2)+'\n');sync_retained([W/'result.json'],[W]);print(json.dumps(result))
 run_guarded(sources,action)
if __name__=='__main__':main()
