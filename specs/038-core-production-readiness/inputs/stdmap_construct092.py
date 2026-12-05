"""Distinguish generic trait dispatch from actual standard Map construction."""
import hashlib,json,os,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');W=P/'typing-extractions/stdmap092construct001'
NAMES=['stdmap_construct092.py','stdmap_construct092_tests.rs','stdmap_construct092_impl.rs','native_command082.py','admission_native081.py','admission_batch082.py']
INCLUDE=['--include','core::iter::traits::iterator::Iterator::map','--include','core::iter::adapters::map::Map','--include','core::iter::adapters::map::{_}::new']
VARIANTS=[('opaque-generic','map_generic',[]),('source-generic','map_generic',INCLUDE),('source-default','map_default',INCLUDE),('source-slice','map_slice',INCLUDE)]
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from source_manifest import verify
from admission_native081 import checked_tool,checked_file
from admission_batch082 import run_guarded
from native_command082 import capture
from retention_io068 import sync_retained
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
 mode=sys.argv[1];tools=json.loads(read(F/'inputs/tools.json'))
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists();guarded(W).mkdir(mode=0o700,parents=True,exist_ok=False)
  for n in NAMES:guarded(W/n).write_bytes(read(F/'inputs'/n))
  guarded(W/'source-before.json').write_text(json.dumps({n:sha(read(W/n)) for n in NAMES})+'\n');sync_retained([W/n for n in NAMES]+[W/'source-before.json'],[W])
  a=select_allocation(F,'phase63');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
  u,f=observe(g);growth=dict(cache_growth=32*1024**2,temporary_growth=16*1024**2,evidence_growth=384*1024,data_growth=384*1024);admit(g.limits,u,f,**growth)
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  guarded(W/'src').mkdir();tests=read(W/'stdmap_construct092_tests.rs');impl=read(W/'stdmap_construct092_impl.rs');assert tests.count(b'#[test]')==6 and impl.count(b'    iter.map(callback)\n')==3
  pivot=tests.index(b'#[cfg(test)]');correct=tests[:pivot]+impl+b'\n'+tests[pivot:];mutant=correct.replace(b'    iter.map(callback)\n',b'    let mut iter = iter;\n    let _ = iter.next();\n    iter.map(callback)\n',1)
  for name,raw in [('native-red.rs',tests),('src/lib.rs',correct),('native-mutant.rs',mutant)]:guarded(W/name).write_bytes(raw)
  guarded(W/'Cargo.toml').write_text('[package]\nname="stdmap092"\nversion="0.0.0"\nedition="2024"\n[workspace]\n');guarded(W/'Cargo.lock').write_text('version = 4\n\n[[package]]\nname = "stdmap092"\nversion = "0.0.0"\n')
  guarded(W/'upstream').mkdir();origin=P/'stdlib092-origins001';index=read(origin/'index.json');rows=json.loads(index)['files'];bodies=[]
  for row in rows:
   raw=read(origin/row['path']);assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['blob']
   guarded(W/'upstream'/row['path']).write_bytes(raw);start=raw.index(b'    fn map<B, F>(self, f: F) -> Map<Self, F>');end=raw.index(b'\n    }',start)+6;body=raw[start:end];assert body.count(b'Map::new(self, f)')==1;bodies.append(body)
  assert bodies[0]==bodies[1];guarded(W/'upstream/index.json').write_bytes(index);guarded(W/'upstream/default-map-method.rs').write_bytes(bodies[0]);guarded(W/'upstream/LICENSE-MIT').write_bytes(read(P/'stdlib091-origins001/LICENSE-MIT'))
  frozen=['native-red.rs','src/lib.rs','native-mutant.rs','Cargo.toml','Cargo.lock','upstream/index.json','upstream/native-iterator.rs','upstream/analysis-iterator.rs','upstream/default-map-method.rs','upstream/LICENSE-MIT']
  plan=dict(format='core038.stdmap092-construct-plan.v1',native_baseline=quality['files_manifest'],source_hashes={n:sha(read(W/n)) for n in NAMES},frozen_hashes={n:sha(read(W/n)) for n in frozen},variants=VARIANTS,default_method_sources_equal=True,preflight=dict(usage=u,free=f,projection=growth),scope='Six native construction/dispatch controls, compiled missing-helper red and consume-first wrong-Rust control; strict actual-source acquisition diagnostics. The helper design exists before the missing-helper compile, so this is not chronological test-first qualification. No source/tool/model replacement and no proof acceptance until independently Lean checked.',whole_product_complete=False)
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');guarded(F/'inputs/stdmap-construct092-binding001.json').write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n');sync_retained([W/'plan.json',*[W/n for n in frozen]],[W,W/'src',W/'upstream']);print('Prepared generic/default/slice map construction subjects.');return
 if mode!='run':raise ValueError('StdMapConstructMode')
 binding=json.loads(read(F/'inputs/stdmap-construct092-binding001.json'));assert sha(read(W/'plan.json'))==binding['plan_sha256'];plan=json.loads(read(W/'plan.json'))
 for label,names in [('native',['rustc','cc']),('analysis',['rustc','cargo','charon','charon-driver','aeneas'])]:
  for name in names:checked_tool(tools[label][name])
 env={**os.environ,**tools['analysis_environment'],'CARGO_HOME':str(P/'cargo-home'),'CARGO_TARGET_DIR':str(W/'target'),'TMPDIR':str(P/'tmp')};env['RUSTFLAGS']=env.get('RUSTFLAGS','')+' -C linker-flavor=gcc -C link-arg=-fuse-ld=bfd'
 def sources():
  assert sha(read(W/'plan.json'))==binding['plan_sha256']
  for n,d in plan['source_hashes'].items():assert sha(read(W/n))==sha(read(F/'inputs'/n))==d
  for n,d in plan['frozen_hashes'].items():assert sha(read(W/n))==d
  verify(R,E,plan['native_baseline'])
 def action():
  native=[];rows=[]
  for label,source in [('missing-helper',W/'native-red.rs'),('correct',W/'src/lib.rs'),('consume-first',W/'native-mutant.rs')]:
   binary=W/(label+'-tests.exe');flags=['--test',str(source),'--crate-name','stdmap092','--edition=2024','-Copt-level=1','-Cdebuginfo=0','-Cdebug-assertions=true','-Coverflow-checks=true','-Ccodegen-units=17','-Cembed-bitcode=no','-Clto=off','-Clinker='+tools['native']['cc']['path'],'-o',str(binary)]
   code,stdout,stderr=capture(W,label+'-build',[tools['native']['rustc']['path'],*flags],env,expected={1} if label=='missing-helper' else {0},timeout=180,file_limit_bytes=32*1024**2)
   if label=='missing-helper':assert b'E0425' in stderr and b'map_generic' in stderr;native.append(dict(label=label,compile_exit=code));continue
   assert stderr==b'';code,stdout,stderr=capture(W,label+'-tests',[str(binary)],env,expected={0} if label=='correct' else {101},timeout=60)
   if label=='correct':assert b'6 passed; 0 failed' in stdout and b'generic_call_dispatches_to_override - should panic ... ok' in stdout
   else:assert b'generic_default_preserves_first_item ... FAILED' in stdout and b'generic_default_preserves_order_and_callback_state ... FAILED' in stdout
   native.append(dict(label=label,compile_exit=0,test_exit=code,binary=checked_file(binary)))
  try:
   for label,root,extra in plan['variants']:
    out=guarded(W/label);out.mkdir(mode=0o700);argv=[tools['analysis']['charon']['path'],'cargo','--preset','aeneas','--sysroot','default','--error-on-warnings','--mir','promoted','--start-from','crate::'+root,*extra,'--dest-file',str(out/'stdmap092.llbc'),'--','--manifest-path',str(W/'Cargo.toml'),'--lib','--locked','--offline']
    code,*_=capture(out,'charon',argv,env,expected={0,1,2},timeout=180,file_limit_bytes=32*1024**2);row=dict(name=label,root=root,charon_exit_code=code,aeneas_exit_code=None);rows.append(row)
    if code!=0:continue
    ir=json.loads(read(out/'stdmap092.llbc'));assert ir['has_errors'] is False;functions=[f for f in ir['translated']['fun_decls'] if f];selected=[]
    for function in functions:
     names=[x.get('Ident',[None])[0] for x in function['item_meta']['name']];last=names[-1]
     if (names[:4]==['core','iter','adapters','map'] and last in ['new','next']) or (names[:4]==['core','iter','traits','iterator'] and last=='map'):
      body=function['body'];selected.append(dict(id=function['def_id'],name=function['item_meta']['name'],body_kind=next(iter(body)) if isinstance(body,dict) else body))
    row.update(ir=checked_file(out/'stdmap092.llbc'),functions=len(functions),selected=selected,actual_options=ir['translated']['options']);generated=guarded(out/'generated');generated.mkdir()
    code,*_=capture(out,'aeneas',[tools['analysis']['aeneas']['path'],'-backend','lean','-warnings-as-errors','-emit-json','-strict-joins','-split-files','-gen-lib-entry','-dest',str(generated),str(out/'stdmap092.llbc')],env,expected={0,1,2},timeout=180,file_limit_bytes=32*1024**2);row.update(aeneas_exit_code=code,generated_names=sorted(x.name for x in generated.iterdir()))
  finally:
   result=dict(format='core038.stdmap092-construct-result.v1',native=native,variants=rows,source_correspondence='unestablished',lean_kernel_check='not_run',scope=plan['scope'],whole_product_complete=False);guarded(W/'result.json').write_text(json.dumps(result,indent=2)+'\n');sync_retained([W/'result.json'],[W]);print(json.dumps(dict(native=native,variants=[{k:r[k] for k in ['name','root','charon_exit_code','aeneas_exit_code']} for r in rows],whole_product_complete=False)))
  if any(r['charon_exit_code']!=0 or r['aeneas_exit_code']!=0 for r in rows):raise SystemExit(1)
 run_guarded(sources,action)
if __name__=='__main__':main()
