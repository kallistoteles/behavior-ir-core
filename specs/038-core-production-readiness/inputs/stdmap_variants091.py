"""Fresh changed-source and audit controls for the declared std Map step only."""
import hashlib,json,os,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');W=P/'typing-extractions/stdmap091variants002';ORIGIN=P/'typing-extractions/stdmap091fields001';PROOF=P/'stdmap091-proof-reused001'
NAMES=['stdmap_variants091.py','stdmap_fields091.py','stdmap_step091.lean','stdmap-step091-roots.json','native_command082.py','admission_native081.py','admission_batch082.py','reused_proofs091.py','replay_tool091.py','replay_window091.py','evaluation-dispatch-foundations071.json']
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from phase_profile_logic import require_closed
from source_manifest import verify
from admission_native081 import checked_file,checked_tool
from admission_batch082 import run_guarded
from native_command082 import capture
from retention_io068 import sync_retained
sha=lambda b:hashlib.sha256(b).hexdigest()

def main():
 mode=sys.argv[1]
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists();guarded(W).mkdir(mode=0o700,parents=True,exist_ok=False)
  for n in NAMES:guarded(W/n).write_bytes(read(F/'inputs'/n))
  guarded(W/'source-before.json').write_text(json.dumps({n:sha(read(W/n)) for n in NAMES})+'\n');sync_retained([W/n for n in NAMES]+[W/'source-before.json'],[W])
  a=select_allocation(F,'phase63');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
  u,f=observe(g);growth=dict(cache_growth=48*1024**2,temporary_growth=32*1024**2,evidence_growth=384*1024,data_growth=384*1024);admit(g.limits,u,f,**growth)
  require_closed(json.loads(read(E/'stdmap091-proof-reused001/receipt.json')),json.loads(read(E/'stdmap091-proof-reused001-source-after.json')),{0})
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  library=json.loads(read(PROOF/'import-context.json'));original=read(ORIGIN/'src/lib.rs');assert original.count(b'    state.next()\n')==1
  proof=read(W/'stdmap_step091.lean').decode();start=proof.index('theorem method_exact');body=proof.index(' := by',start);finish=proof.index('\n/-- The actual caller',body)
  axiom=proof[start:body].replace('theorem method_exact','axiom injected_map_step',1)
  injected=proof[:start]+axiom+'\n\n'+proof[start:body]+' := by\n  exact injected_map_step it callback state\n'+proof[finish:]
  weak=proof[:proof.index('theorem none_independent_of_callback')]+'theorem none_independent_of_callback : True := by trivial\n\nend StdMapStep091\n'
  frozen={}
  for label,replacement,lean in [('benign',b'    std::iter::Iterator::next(state)\n',proof),('wrong-rust',b'    let _ = state.next();\n    None\n',proof),('weakened-type',None,weak),('injected-axiom',None,injected)]:
   out=guarded(W/label);out.mkdir(mode=0o700);project=guarded(out/'project');project.mkdir();guarded(project/'Stdmap091').mkdir();guarded(out/'compiled').mkdir()
   guarded(project/'StdMapStep091.lean').write_text(lean)
   imports=guarded(out/'imports');imports.mkdir()
   for entry in library['entries']:
    source=guarded(Path(library['root'])/entry['path']);raw=read(source);assert (len(raw),sha(raw))==(entry['bytes'],entry['sha256'])
    target=guarded(imports/entry['path']);target.parent.mkdir(mode=0o700,parents=True,exist_ok=True);os.link(source,target)
   local_context={**library,'root':str(imports)};guarded(out/'import-context.json').write_text(json.dumps(local_context)+'\n')
   names=['project/StdMapStep091.lean','import-context.json']
   if replacement is not None:
    guarded(out/'src').mkdir();guarded(out/'src/lib.rs').write_bytes(original.replace(b'    state.next()\n',replacement))
    for name in ['Cargo.toml','Cargo.lock']:guarded(out/name).write_bytes(read(ORIGIN/name))
    names+=['src/lib.rs','Cargo.toml','Cargo.lock']
   frozen[label]={n:sha(read(out/n)) for n in names}
  for n in ['import-context.json','replay-tool.json']:guarded(W/n).write_bytes(read(PROOF/n))
  plan=dict(format='core038.stdmap091-variants.v1',source_hashes={n:sha(read(W/n)) for n in NAMES},frozen=frozen,context_hashes={n:sha(read(W/n)) for n in ['import-context.json','replay-tool.json']},original_rust_sha256=sha(original),proof_source_sha256=sha(proof.encode()),native_baseline=quality['files_manifest'],preflight=dict(usage=u,free=f,projection=growth),scope='Fresh benign/wrong actual Rust wrapper acquisition; exact frozen eight theorem expectations; changed theorem/axiom audit controls. Imported Map representation/dictionaries/native compiler/heap/full Core remain unestablished.',whole_product_complete=False)
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');guarded(F/'inputs/stdmap-variants091-binding002.json').write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n');sync_retained([W/'plan.json',W/'import-context.json',W/'replay-tool.json',*[W/label/n for label,names in frozen.items() for n in names]],[W]);print('Prepared four frozen source/proof controls.');return
 if mode!='run':raise ValueError('StdMapVariantsMode')
 binding=json.loads(read(F/'inputs/stdmap-variants091-binding002.json'));assert sha(read(W/'plan.json'))==binding['plan_sha256'];plan=json.loads(read(W/'plan.json'))
 tools=json.loads(read(F/'inputs/tools.json'))
 for name in ['rustc','cargo','charon','charon-driver','aeneas']:checked_tool(tools['analysis'][name])
 from model_gate import tools as proof_tools
 from nonpos_lean_probe_v2 import dependency_library_paths
 from reused_proofs091 import check_declared_proof_reused091
 from replay_tool091 import validate
 from stdmap_proof_reused091 import verify_imports,manifest_rows
 from stdmap_fields091 import PATTERN
 config=proof_tools();backend=Path(tools['backend']);context=json.loads(read(W/'import-context.json'));reference=json.loads(read(W/'replay-tool.json'));roots=json.loads(read(W/'stdmap-step091-roots.json'))
 env={**os.environ,**tools['analysis_environment'],'CARGO_HOME':str(P/'cargo-home'),'CARGO_TARGET_DIR':str(W/'target'),'TMPDIR':str(P/'tmp')};env['RUSTFLAGS']=env.get('RUSTFLAGS','')+' -C linker-flavor=gcc -C link-arg=-fuse-ld=bfd'
 def sources():
  assert sha(read(W/'plan.json'))==binding['plan_sha256']
  for n,d in plan['source_hashes'].items():assert sha(read(W/n))==sha(read(F/'inputs'/n))==d
  for label,names in plan['frozen'].items():
   for n,d in names.items():assert sha(read(W/label/n))==d
  for n,d in plan['context_hashes'].items():assert sha(read(W/n))==d
  assert sha(read(ORIGIN/'src/lib.rs'))==plan['original_rust_sha256']
  manifest_rows(read(PROOF/'library-manifest.json'));verify_imports(context['entries']);validate(reference,Path(config['sdk']));verify(R,E,plan['native_baseline'])
 def action():
  rows=[]
  for label in plan['frozen']:
   out=guarded(W/label);project=guarded(out/'project');row=dict(name=label);rows.append(row)
   if label in ['benign','wrong-rust']:
    argv=[tools['analysis']['charon']['path'],'cargo','--preset','aeneas','--sysroot','default','--error-on-warnings','--mir','promoted','--start-from','crate::map_step','--include',PATTERN,'--include','core::iter::adapters::map::Map','--dest-file',str(out/'stdmap091.llbc'),'--','--manifest-path',str(out/'Cargo.toml'),'--lib','--locked','--offline']
    code,*_=capture(out,'charon',argv,env,expected={0},timeout=180,file_limit_bytes=32*1024**2);row['charon_exit_code']=code
    ir=json.loads(read(out/'stdmap091.llbc'));assert ir['has_errors'] is False
    fs=ir['translated']['fun_decls'];steps=[f for f in fs if f and [p.get('Ident',[None])[0] for p in f['item_meta']['name'][:4]]==['core','iter','adapters','map'] and f['item_meta']['name'][-1].get('Ident',[None])[0]=='next'];assert len(steps)==1 and 'Structured' in steps[0]['body']
    maps=[t for t in ir['translated']['type_decls'] if t and t['item_meta']['name'][-1].get('Ident',[None])[0]=='Map'];assert len(maps)==1 and 'Struct' in maps[0]['kind'] and [field['name'] for field in maps[0]['kind']['Struct']]==['iter','f']
    generated=guarded(out/'generated');generated.mkdir();code,*_=capture(out,'aeneas',[tools['analysis']['aeneas']['path'],'-backend','lean','-warnings-as-errors','-emit-json','-strict-joins','-split-files','-gen-lib-entry','-dest',str(generated),str(out/'stdmap091.llbc')],env,expected={0},timeout=180,file_limit_bytes=32*1024**2);row.update(aeneas_exit_code=code,actual_std_next='Structured',retained_declarations=sum(f is not None for f in fs),ir=checked_file(out/'stdmap091.llbc'))
    assert not guarded(generated/'FunsExternal_Template.lean').exists()
   else:generated=guarded(W/'benign/generated')
   for name in ['Types.lean','Funs.lean']:guarded(project/'Stdmap091'/name).write_bytes(read(generated/name))
   modules=['Stdmap091.Types','Stdmap091.Funs','StdMapStep091'];expected={n:sha(read(project/(n.replace('.','/')+'.lean'))) for n in modules}
   local_context=json.loads(read(out/'import-context.json'))
   lean_env={**os.environ,**config['environment'],'LEAN_PATH':os.pathsep.join(map(str,[out/'compiled',Path(local_context['root']),*dependency_library_paths(backend)])),'LEAN_NUM_THREADS':'1','MALLOC_ARENA_MAX':'2','TMPDIR':str(P/'tmp')};lean_env.pop('LD_PRELOAD',None)
   try:
    result=check_declared_proof_reused091(replay_tool=reference,project=project,compiled=out/'compiled',sdk=Path(config['sdk']),backend=backend,env=lean_env,modules=modules,roots=roots,expected_files=expected,out=out/'check',kernel_mode='selected-root-literal-replay-v2',imported_context=local_context)
   except ValueError as error:
    row['rejected']=str(error)
    target='lean-StdMapStep091' if label=='wrong-rust' else 'lean-Audit'
    assert label!='benign' and str(error)=='DeclaredProofCommand:'+target
    record=json.loads(read(out/'check'/target/'result.json'));assert type(record['exit_code']) is int and record['exit_code']!=0
    if label!='wrong-rust':
     assert json.loads(read(out/'check/lean-StdMapStep091/result.json'))['exit_code']==0
     wanted=b'Wrong expected theorem type' if label=='weakened-type' else b'Unexpected transitive axiom'
     assert wanted in read(out/'check'/target/'stdout.txt')+read(out/'check'/target/'stderr.txt')
   else:
    assert label=='benign' and result['status']=='proved_for_declared_subject';row.update(status=result['status'],roots=len(result['expected_roots']),selected_declarations=result['export_policy']['declaration_count']);guarded(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
   row['source_sha256']=expected;guarded(W/'result.json').write_text(json.dumps(dict(format=plan['format'],rows=rows,scope=plan['scope'],whole_product_complete=False),indent=2)+'\n');sync_retained([W/'result.json'],[W])
  print(json.dumps(dict(rows=rows,whole_product_complete=False)))
 run_guarded(sources,action)
if __name__=='__main__':main()
