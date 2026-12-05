"""Fresh independent replay of three frozen roots in the rebuilt library context."""
import hashlib
import json
import os
import sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');W=P/'library093-proof003';BUILD=P/'library093-build002'
NAMES=['library_proof093.py','reused_proofs091.py','replay_tool091.py','stdmap-model092-roots.json','native_command082.py','admission_batch082.py','admission_native081.py']
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from phase_profile_logic import require_closed
from source_manifest import verify
from retention_io068 import sync_retained
from admission_batch082 import run_guarded
sha=lambda b:hashlib.sha256(b).hexdigest()

def main():
 mode=sys.argv[1]
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists();guarded(W).mkdir(mode=0o700,exist_ok=False)
  for n in NAMES:guarded(W/n).write_bytes(read(F/'inputs'/n))
  guarded(W/'source-before.json').write_text(json.dumps({n:sha(read(W/n)) for n in NAMES})+'\n');sync_retained([W/n for n in NAMES]+[W/'source-before.json'],[W])
  a=select_allocation(F,'phase64');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
  u,f=observe(g);growth=dict(cache_growth=24*1024**2,temporary_growth=8*1024**2,evidence_growth=384*1024,data_growth=384*1024);admit(g.limits,u,f,**growth)
  require_closed(json.loads(read(E/'library093-build002/receipt.json')),json.loads(read(E/'library093-build002-source-after.json')),{0})
  result=json.loads(read(BUILD/'result.json'));assert result['status']=='affected_library_closure_compiled_and_consumer_checked' and result['rebuilt_modules']==52
  for sub in ['project','compiled']:guarded(W/sub).mkdir(mode=0o700)
  source=read(BUILD/'project/LibraryConsumer093.lean');guarded(W/'project/LibraryConsumer093.lean').write_bytes(source)
  context=read(BUILD/'library-manifest.json');manifest=json.loads(context);assert len(manifest['entries'])==3236 and manifest['root']==str(BUILD/'compiled')
  guarded(W/'imports').mkdir(mode=0o700)
  for row in manifest['entries']:
   source=guarded(Path(manifest['root'])/row['path']);b=read(source);assert (len(b),sha(b))==(row['bytes'],row['sha256'])
   target=guarded(W/'imports'/row['path']);target.parent.mkdir(mode=0o700,parents=True,exist_ok=True);os.link(source,target)
  producer_manifest_sha256=sha(context);manifest['root']=str(W/'imports');context=(json.dumps(manifest,indent=2)+'\n').encode()
  guarded(W/'library-manifest.json').write_bytes(context);guarded(W/'replay-tool.json').write_bytes(read(P/'stdmap091-proof-reused001/replay-tool.json'))
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  plan=dict(source_hashes={n:sha(read(W/n)) for n in NAMES},frozen_hashes={n:sha(read(W/n)) for n in ['project/LibraryConsumer093.lean','library-manifest.json','replay-tool.json']},producer_manifest_sha256=producer_manifest_sha256,producer_result_sha256=sha(read(BUILD/'result.json')),native_baseline=quality['files_manifest'],preflight=dict(usage=u,free=f,projection=growth),scope='Three unchanged Type0 expectations over the actual privately rebuilt library context, independently audited and selected-root replayed. No native Rust constructor/dictionary/heap/compiler/ABI relation, rebuilt Aeneas executable or production acceptance.',whole_product_complete=False)
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');guarded(F/'inputs/library-proof093-binding003.json').write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n');sync_retained([W/'plan.json',W/'library-manifest.json',W/'replay-tool.json',W/'project/LibraryConsumer093.lean'],[W,W/'project']);print('Prepared fresh proof over rebuilt3236-file context.');return
 if mode!='run':raise ValueError('LibraryProofMode')
 binding=json.loads(read(F/'inputs/library-proof093-binding003.json'));assert sha(read(W/'plan.json'))==binding['plan_sha256'];plan=json.loads(read(W/'plan.json'))
 from model_gate import tools
 from nonpos_lean_probe_v2 import dependency_library_paths
 from reused_proofs091 import check_declared_proof_reused091
 config=tools();sdk=Path(config['sdk']);backend=Path(json.loads(read(F/'inputs/tools.json'))['backend']);context=json.loads(read(W/'library-manifest.json'))
 env={**os.environ,**config['environment'],'LEAN_PATH':os.pathsep.join(map(str,[W/'compiled',Path(context['root']),*dependency_library_paths(backend)])),'LEAN_NUM_THREADS':'1','MALLOC_ARENA_MAX':'2','TMPDIR':str(P/'tmp')};env.pop('LD_PRELOAD',None)
 def sources():
  assert sha(read(W/'plan.json'))==binding['plan_sha256']
  for n,d in plan['source_hashes'].items():assert sha(read(W/n))==sha(read(F/'inputs'/n))==d
  for n,d in plan['frozen_hashes'].items():assert sha(read(W/n))==d
  assert sha(read(BUILD/'result.json'))==plan['producer_result_sha256']
  assert sha(read(BUILD/'library-manifest.json'))==plan['producer_manifest_sha256']
  for row in context['entries']:
   b=read(Path(context['root'])/row['path']);assert (len(b),sha(b))==(row['bytes'],row['sha256'])
  verify(R,E,plan['native_baseline'])
 def action():
  result=check_declared_proof_reused091(project=W/'project',compiled=W/'compiled',sdk=sdk,backend=backend,env=env,modules=['LibraryConsumer093'],roots=json.loads(read(W/'stdmap-model092-roots.json')),expected_files={'LibraryConsumer093':plan['frozen_hashes']['project/LibraryConsumer093.lean']},out=W/'check',kernel_mode='selected-root-literal-replay-v2',imported_context=context,replay_tool=json.loads(read(W/'replay-tool.json')))
  guarded(W/'result.json').write_text(json.dumps(dict(result,scope=plan['scope']),indent=2)+'\n');sync_retained([W/'result.json'],[W]);print(json.dumps(dict(status=result['status'],roots=len(result['expected_roots']),selected_declarations=result['export_policy']['declaration_count'],kernel_scope=result['kernel_scope'],whole_product_complete=False)))
 run_guarded(sources,action)
if __name__=='__main__':main()
