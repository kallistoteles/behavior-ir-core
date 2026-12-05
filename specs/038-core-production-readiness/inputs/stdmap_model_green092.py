"""Compile an actual private backend-library candidate and check declared model laws."""
import difflib,hashlib,json,os,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');W=P/'stdlib092-model-green009';ORIGIN=P/'stdlib092-model-red003'
NAMES=['stdmap_model_green092.py','iterator_map_model092.py','stdmap_model092.lean','stdmap-model092-roots.json','evaluation-dispatch-foundations071.json','reused_proofs091.py','replay_tool091.py','replay_window091.py','stdmap_proof_reused091.py','native_command082.py','admission_native081.py','admission_batch082.py']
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
  a=select_allocation(F,'phase64');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
  u,f=observe(g);growth=dict(cache_growth=24*1024**2,temporary_growth=16*1024**2,evidence_growth=384*1024,data_growth=384*1024);admit(g.limits,u,f,**growth)
  require_closed(json.loads(read(E/'stdmap092-model-red003/receipt.json')),json.loads(read(E/'stdmap092-model-red003-source-after.json')),{0})
  red=json.loads(read(ORIGIN/'result.json'));assert red['status']=='observed_missing_interface_red' and red['source_sha256']==sha(read(W/'stdmap_model092.lean'))
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  from iterator_map_model092 import candidate,PIN
  original=read(ORIGIN/'Iter-before.lean');assert sha(original)==PIN;model=candidate(original)
  for directory in ['project/Aeneas/Std/Core','library-compiled/Aeneas/Std/Core','registry-before','registry-after','proof/project','proof/compiled','proof/imports','mutant/project','mutant/compiled']:guarded(W/directory).mkdir(mode=0o700,parents=True,exist_ok=True)
  guarded(W/'project/Aeneas/Std/Core/Iter.lean').write_bytes(model);guarded(W/'Iter-before.lean').write_bytes(original);guarded(W/'candidate.patch').write_text(''.join(difflib.unified_diff(original.decode().splitlines(True),model.decode().splitlines(True),fromfile='pinned/Iter.lean',tofile='candidate/Iter.lean')))
  registry='module\npublic import Aeneas.Std.Core.Iter\npublic import Aeneas.Extract.Extract\nrun_meta Aeneas.Extract.print\n';guarded(W/'project/Registry092.lean').write_text(registry)
  proof=read(W/'stdmap_model092.lean');guarded(W/'proof/project/StdMapModel092.lean').write_bytes(proof);assert proof.count(b'  it.map callback iter f\n')==1;guarded(W/'mutant/project/StdMapModel092.lean').write_bytes(proof.replace(b'  it.map callback iter f\n',b'  core.iter.traits.iterator.Iterator.map.default iter f\n'))
  from stdmap_proof_reused091 import manifest_rows
  raw=read(ORIGIN/'library-manifest.json');m=manifest_rows(raw)
  for row in m['entries']:
   source=guarded(ORIGIN/'imports'/row['path']);b=read(source);assert (len(b),sha(b))==(row['bytes'],row['sha256']);target=guarded(W/'proof/imports'/row['path']);target.parent.mkdir(mode=0o700,parents=True,exist_ok=True);os.link(source,target)
   if not row['path'].startswith('Aeneas/Std/Core/Iter.'):
    target=guarded(W/'library-compiled'/row['path']);target.parent.mkdir(mode=0o700,parents=True,exist_ok=True);os.link(source,target)
  guarded(W/'library-manifest.json').write_bytes(raw);guarded(W/'replay-tool.json').write_bytes(read(P/'stdmap091-proof-reused001/replay-tool.json'))
  frozen=['project/Aeneas/Std/Core/Iter.lean','project/Registry092.lean','proof/project/StdMapModel092.lean','mutant/project/StdMapModel092.lean','Iter-before.lean','candidate.patch','library-manifest.json','replay-tool.json']
  plan=dict(source_hashes={n:sha(read(W/n)) for n in NAMES},frozen_hashes={n:sha(read(W/n)) for n in frozen},native_baseline=quality['files_manifest'],preflight=dict(usage=u,free=f,projection=growth),original_model_sha256=PIN,scope='Private actual backend-library source candidate, compiled registry metadata and three independently expected model laws. Pinned Aeneas binary still has the old registry; no new Rust constructor translation/proof, full library adoption, native correspondence or whole-orchestration qualification.',whole_product_complete=False);guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');guarded(F/'inputs/stdmap-model-green092-binding009.json').write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n');sync_retained([W/'plan.json',*[W/n for n in frozen]],[W,W/'project',W/'proof']);print('Prepared private actual backend-library candidate after observed old-interface red.');return
 if mode!='run':raise ValueError('StdMapModelGreenMode')
 binding=json.loads(read(F/'inputs/stdmap-model-green092-binding009.json'));assert sha(read(W/'plan.json'))==binding['plan_sha256'];plan=json.loads(read(W/'plan.json'))
 from model_gate import tools
 from nonpos_lean_probe_v2 import dependency_library_paths
 from stdmap_proof_reused091 import manifest_rows
 from replay_tool091 import validate
 from reused_proofs091 import check_declared_proof_reused091
 config=tools();sdk=Path(config['sdk']);backend=Path(json.loads(read(F/'inputs/tools.json'))['backend']);reference=json.loads(read(W/'replay-tool.json'));base=manifest_rows(read(W/'library-manifest.json'));changed=[]
 def environment(paths):
  env={**os.environ,**config['environment'],'LEAN_PATH':os.pathsep.join(map(str,[*paths,*dependency_library_paths(backend)])),'LEAN_NUM_THREADS':'1','MALLOC_ARENA_MAX':'2','TMPDIR':str(P/'tmp')};env.pop('LD_PRELOAD',None);return env
 def sources():
  assert sha(read(W/'plan.json'))==binding['plan_sha256']
  for n,d in plan['source_hashes'].items():assert sha(read(W/n))==sha(read(F/'inputs'/n))==d
  for n,d in plan['frozen_hashes'].items():assert sha(read(W/n))==d
  for row in base['entries']:
   b=read(ORIGIN/'imports'/row['path']);assert (len(b),sha(b))==(row['bytes'],row['sha256'])
  validate(reference,sdk);verify(R,E,plan['native_baseline'])
 def action():
  result=dict(scope=plan['scope'],whole_product_complete=False)
  try:
   argv=[str(sdk/'bin/lean'),'-j1','-s131072','-M4096','-R',str(W/'project')]
   code,*_=capture(W,'candidate-library',[*argv,'-o',str(W/'library-compiled/Aeneas/Std/Core/Iter.olean'),'-i',str(W/'library-compiled/Aeneas/Std/Core/Iter.ilean'),str(W/'project/Aeneas/Std/Core/Iter.lean')],environment([W/'library-compiled',ORIGIN/'imports']),expected={0,1},timeout=300,max_bytes=8*1024**2,file_limit_bytes=8*1024**2);result['candidate_compile_exit']=code
   if code!=0:raise ValueError('CandidateIteratorCompilation')
   capture(W,'registry-before',[*argv,'-o',str(W/'registry-before/Registry092.olean'),str(W/'project/Registry092.lean')],environment([W/'registry-before',ORIGIN/'imports']),expected={0},timeout=180,max_bytes=8*1024**2,file_limit_bytes=8*1024**2)
   entries=[];removed_build_metadata=[]
   runtime={'Iter.ilean','Iter.ir','Iter.ir.sig','Iter.olean','Iter.olean.private','Iter.olean.server'}
   produced={p.name for p in guarded(W/'library-compiled/Aeneas/Std/Core').iterdir() if p.name.startswith('Iter.')};assert produced==runtime
   for row in base['entries']:
    row=dict(row)
    if row['path'].startswith('Aeneas/Std/Core/Iter.'):
     target=guarded(W/'proof/imports'/row['path']);target.unlink()
     if Path(row['path']).name not in runtime:
      assert row['path'].endswith(('.hash','.trace'));removed_build_metadata.append(row['path']);continue
     raw=read(W/'library-compiled'/row['path']);target.write_bytes(raw);row.update(bytes=len(raw),sha256=sha(raw));changed.append(row['path'])
    entries.append(row)
   assert len(changed)==6 and len(removed_build_metadata)==7 and len(entries)==3593;result['excluded_stale_build_receipts']=removed_build_metadata
   context=dict(format='core036.declared-import-context.v2',root=str(W/'proof/imports'),entries=entries);guarded(W/'proof/import-context.json').write_text(json.dumps(context)+'\n')
   capture(W,'registry-after',[*argv,'-o',str(W/'registry-after/Registry092.olean'),str(W/'project/Registry092.lean')],environment([W/'registry-after',W/'library-compiled',W/'proof/imports']),expected={0},timeout=180,max_bytes=8*1024**2,file_limit_bytes=8*1024**2)
   def descriptor_lines(raw):return {line.strip() for line in raw.decode().splitlines() if line.strip() and not line.lstrip().startswith('(*')}
   before=descriptor_lines(read(W/'registry-before.stdout.txt'));after=descriptor_lines(read(W/'registry-after.stdout.txt'));removed=before-after;added=after-before
   assert len(removed)==1 and len(added)==2 and all('Iterator' in line for line in [*removed,*added])
   trait=[line for line in added if line.startswith('mk_trait_decl ')];funs=[line for line in added if line.startswith('mk_fun ')];assert len(trait)==len(funs)==1 and '("map", "map")' in trait[0] and 'core::iter::traits::iterator::Iterator::map' in funs[0]
   result['registry_delta']=dict(removed=sorted(removed),added=sorted(added),all_other_descriptor_lines_equal=True)
   proof=check_declared_proof_reused091(project=W/'proof/project',compiled=W/'proof/compiled',sdk=sdk,backend=backend,env=environment([W/'proof/compiled',W/'proof/imports']),modules=['StdMapModel092'],roots=json.loads(read(W/'stdmap-model092-roots.json')),expected_files={'StdMapModel092':sha(read(W/'proof/project/StdMapModel092.lean'))},out=W/'proof/check',kernel_mode='selected-root-literal-replay-v2',imported_context=context,replay_tool=reference);guarded(W/'proof/result.json').write_text(json.dumps(proof,indent=2)+'\n');result.update(model_laws=proof['status'],roots=len(proof['expected_roots']),selected_declarations=proof['export_policy']['declaration_count'])
   code,out,err=capture(W,'wrong-dispatch',[str(sdk/'bin/lean'),'-j1','-s131072','-M4096','-R',str(W/'mutant/project'),'-o',str(W/'mutant/compiled/StdMapModel092.olean'),str(W/'mutant/project/StdMapModel092.lean')],environment([W/'mutant/compiled',W/'proof/imports']),expected={1},timeout=180,max_bytes=8*1024**2,file_limit_bytes=8*1024**2);assert b'rfl' in out+err and b'fail Error.panic' in out+err;result.update(wrong_dispatch_exit=code,status='candidate_library_and_declared_model_laws_checked')
  finally:
   result['updated_import_companions']=changed;guarded(W/'result.json').write_text(json.dumps(result,indent=2)+'\n');sync_retained([W/'result.json'],[W]);print(json.dumps(result))
 run_guarded(sources,action)
if __name__=='__main__':main()
