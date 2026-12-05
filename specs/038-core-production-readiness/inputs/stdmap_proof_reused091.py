"""Fresh checking of actual-source-derived Map step equations; no whole-Core acceptance."""
import hashlib,json,os,stat,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');W=P/'stdmap091-proof-reused001';ORIGIN=P/'typing-extractions/stdmap091fields001/source-fields'
NAMES=['stdmap_proof_reused091.py','stdmap_step091.lean','stdmap-step091-roots.json','evaluation-dispatch-foundations071.json','reused_proofs091.py','replay_tool091.py','replay_window091.py','reused-proof091-derivation.json']
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from phase_profile_logic import require_closed
from source_manifest import verify
from admission_native081 import checked_file
from admission_batch082 import run_guarded
from retention_io068 import sync_retained
sha=lambda b:hashlib.sha256(b).hexdigest()
def manifest_rows(raw):
 expected=json.loads(read(F/'inputs/evaluation-dispatch-foundations071.json'))['library_manifest_sha256']
 if sha(raw)!=expected:raise ValueError('LibraryManifestPin')
 m=json.loads(raw);assert len(m['entries'])==3600 and m['bytes']==201918398
 for r in m['entries']:
  p=Path(r['path']);assert not p.is_absolute() and '..' not in p.parts and not {'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'}&set(p.parts)
  assert 0<=r['bytes']<=32*1024**2
 return m
def verify_imports(rows):
 expected={r['path']:r for r in rows};seen=set();pending=[W/'imports']
 while pending:
  directory=guarded(pending.pop())
  with os.scandir(directory) as entries:
   for entry in entries:
    if entry.name in {'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'}:raise ValueError('ProtectedImportName')
    p=guarded(Path(entry.path));info=entry.stat(follow_symlinks=False)
    if stat.S_ISDIR(info.st_mode):pending.append(p);continue
    name=str(p.relative_to(W/'imports'))
    if not stat.S_ISREG(info.st_mode) or name not in expected:raise ValueError('UnexpectedLibraryFile')
    raw=read(p);r=expected[name]
    if (len(raw),sha(raw))!=(r['bytes'],r['sha256']):raise ValueError('LibraryFileIdentity')
    seen.add(name)
 if seen!=set(expected):raise ValueError('MissingLibraryFile')
def main():
 mode=sys.argv[1]
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists();guarded(W).mkdir(mode=0o700,exist_ok=False)
  for n in NAMES:guarded(W/n).write_bytes(read(F/'inputs'/n))
  guarded(W/'source-before.json').write_text(json.dumps({n:sha(read(W/n)) for n in NAMES})+'\n');sync_retained([W/n for n in NAMES]+[W/'source-before.json'],[W])
  a=select_allocation(F,'phase63');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
  raw_manifest=read(P/'dispatch071-library002/manifest.json');m=manifest_rows(raw_manifest);owned=P/'stdmap091-proof001/imports';pinned=Path(json.loads(read(F/'inputs/tools.json'))['backend'])/'.lake/build/lib/lean';assert m['source']==str(pinned)
  missing=[r for r in m['entries'] if not guarded(owned/r['path']).exists()];copied_bytes=sum(r['bytes'] for r in missing)
  u,f=observe(g);growth=dict(cache_growth=copied_bytes+32*1024**2,temporary_growth=32*1024**2,evidence_growth=384*1024,data_growth=384*1024);admit(g.limits,u,f,**growth)
  require_closed(json.loads(read(E/'stdmap091-fields001/receipt.json')),json.loads(read(E/'stdmap091-fields001-source-after.json')),{0})
  assert not guarded(ORIGIN/'generated/FunsExternal_Template.lean').exists()
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  guarded(W/'imports').mkdir();files=[]
  for r in m['entries']:
   source=guarded(owned/r['path']);existing=source.exists()
   if not existing:source=guarded(pinned/r['path'])
   info=source.lstat();assert stat.S_ISREG(info.st_mode)
   raw=read(source);assert (len(raw),sha(raw))==(r['bytes'],r['sha256'])
   target=guarded(W/'imports'/r['path']);target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
   if existing:os.link(source,target)
   else:
    with target.open('xb') as out:out.write(raw)
   files.append(target)
  verify_imports(m['entries']);controls=[];selected=guarded(W/'imports/Aeneas.olean.server');original=read(selected)
  for label,payload,wanted in [('missing',None,'MissingLibraryFile'),('corrupt',b'changed compiler input','LibraryFileIdentity')]:
   selected.unlink()
   if payload is not None:selected.write_bytes(payload)
   try:verify_imports(m['entries'])
   except ValueError as error:assert str(error)==wanted;controls.append(dict(case=label,rejected=str(error)))
   else:raise ValueError('LibraryControlEscaped')
   if selected.exists():selected.unlink()
   selected.write_bytes(original)
  extra=guarded(W/'imports/unexpected.context');extra.write_bytes(b'unlisted')
  try:verify_imports(m['entries'])
  except ValueError as error:assert str(error)=='UnexpectedLibraryFile';controls.append(dict(case='unlisted',rejected=str(error)))
  else:raise ValueError('LibraryExtraEscaped')
  extra.unlink();verify_imports(m['entries'])
  project=guarded(W/'project');project.mkdir();guarded(W/'compiled').mkdir();guarded(project/'Stdmap091').mkdir()
  modules=['Stdmap091.Types','Stdmap091.Funs','StdMapStep091'];bindings={}
  for module,name in [('Stdmap091.Types','Types.lean'),('Stdmap091.Funs','Funs.lean')]:
   data=read(ORIGIN/'generated'/name);target=guarded(project/(module.replace('.','/')+'.lean'));target.write_bytes(data);bindings[module]=sha(data)
  data=read(W/'stdmap_step091.lean');guarded(project/'StdMapStep091.lean').write_bytes(data);bindings['StdMapStep091']=sha(data)
  imported=dict(format='core036.declared-import-context.v2',root=str(W/'imports'),entries=m['entries']);guarded(W/'import-context.json').write_text(json.dumps(imported)+'\n')
  guarded(W/'library-manifest.json').write_bytes(raw_manifest)
  from replay_tool091 import qualify
  replay=qualify(Path(json.loads(read(F/'inputs/semantic-model-tools.json'))['sdk']));guarded(W/'replay-tool.json').write_text(json.dumps(replay,indent=2)+'\n')
  plan=dict(replay_tool_sha256=sha(read(W/'replay-tool.json')),format='core038.stdmap091-proof-reused-plan.v1',native_baseline=quality['files_manifest'],source_hashes={n:sha(read(W/n)) for n in NAMES},generated=bindings,modules=modules,import_context_sha256=sha(read(W/'import-context.json')),library_manifest_sha256=sha(raw_manifest),library_files=3600,library_bytes=201918398,new_payload_bytes=copied_bytes,restoration_controls=controls,preflight=dict(usage=u,free=f,projection=growth),scope='Actual-source-derived step equations over modeled iterator/callback state. Concrete Rust dictionary/representation/compiler/heap relations and whole Core remain unestablished. Native Rc/Cell traces are finite runtime controls, not proofs of that heap representation.',whole_product_complete=False)
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');guarded(F/'inputs/stdmap-proof-reused091-binding001.json').write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n');sync_retained([W/'plan.json',W/'import-context.json',W/'library-manifest.json',*[project/(n.replace('.','/')+'.lean') for n in modules],*files],[W,project,W/'imports',W/'compiled']);print(json.dumps(dict(prepared=True,restored_files=3600,new_payload_bytes=copied_bytes,controls=controls)));return
 if mode!='run':raise ValueError('StdMapProofMode')
 binding=json.loads(read(F/'inputs/stdmap-proof-reused091-binding001.json'));assert sha(read(W/'plan.json'))==binding['plan_sha256'];plan=json.loads(read(W/'plan.json'))
 from model_gate import tools
 from nonpos_lean_probe_v2 import dependency_library_paths
 from reused_proofs091 import check_declared_proof_reused091
 config=tools();backend=Path(json.loads(read(F/'inputs/tools.json'))['backend']);env={**os.environ,**config['environment'],'LEAN_PATH':os.pathsep.join(map(str,[W/'compiled',W/'imports',*dependency_library_paths(backend)])),'LEAN_NUM_THREADS':'1','MALLOC_ARENA_MAX':'2','TMPDIR':str(P/'tmp')};env.pop('LD_PRELOAD',None)
 def sources():
  assert sha(read(W/'plan.json'))==binding['plan_sha256']
  for n,d in plan['source_hashes'].items():assert sha(read(W/n))==sha(read(F/'inputs'/n))==d
  for n,d in plan['generated'].items():assert sha(read(W/'project'/(n.replace('.','/')+'.lean')))==d
  assert sha(read(W/'replay-tool.json'))==plan['replay_tool_sha256']
  from replay_tool091 import validate
  validate(json.loads(read(W/'replay-tool.json')),Path(config['sdk']))
  assert sha(read(W/'library-manifest.json'))==plan['library_manifest_sha256'];manifest_rows(read(W/'library-manifest.json'))
  assert sha(read(W/'import-context.json'))==plan['import_context_sha256'];verify_imports(json.loads(read(W/'import-context.json'))['entries']);verify(R,E,plan['native_baseline'])
 def action():
  result=check_declared_proof_reused091(replay_tool=json.loads(read(W/'replay-tool.json')),project=W/'project',compiled=W/'compiled',sdk=Path(config['sdk']),backend=backend,env=env,modules=plan['modules'],roots=json.loads(read(W/'stdmap-step091-roots.json')),expected_files=plan['generated'],out=W/'check',kernel_mode='selected-root-literal-replay-v2',imported_context=json.loads(read(W/'import-context.json')))
  result.update(scope=plan['scope'],native_correspondence='unestablished',whole_product_complete=False);guarded(W/'result.json').write_text(json.dumps(result,indent=2)+'\n');sync_retained([W/'result.json'],[W]);print(json.dumps(dict(status=result['status'],roots=len(result['expected_roots']),kernel_scope=result.get('kernel_scope'),whole_product_complete=False)))
 run_guarded(sources,action)
if __name__=='__main__':main()
