"""Probe actual standard-library Map::next bodies under strict pinned extraction."""
import hashlib,json,os,resource,subprocess,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');W=P/'typing-extractions/stdmap091source001'
NAMES=['stdmap_source091.py','stdmap_step091.rs','native_command082.py','admission_native081.py','admission_batch082.py']
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from phase_profile_logic import require_closed
from source_manifest import verify
from admission_native081 import checked_tool,checked_file
from admission_batch082 import run_guarded
from native_command082 import capture
from retention_io068 import sync_retained
sha=lambda b:hashlib.sha256(b).hexdigest()
VARIANTS=[('opaque',[]),('source',['--include','core::iter::adapters::map']),('source-mut',['--include','core::iter::adapters::map','--monomorphize-mut=except-types'])]
def main():
 mode=sys.argv[1];tools=json.loads(read(F/'inputs/tools.json'))
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists();guarded(W).mkdir(mode=0o700,parents=True,exist_ok=False)
  for n in NAMES:guarded(W/n).write_bytes(read(F/'inputs'/n))
  guarded(W/'source-before.json').write_text(json.dumps({n:sha(read(W/n)) for n in NAMES})+'\n');sync_retained([W/n for n in NAMES]+[W/'source-before.json'],[W])
  a=select_allocation(F,'phase62');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
  u,f=observe(g);growth=dict(cache_growth=48*1024**2,temporary_growth=16*1024**2,evidence_growth=384*1024,data_growth=384*1024);admit(g.limits,u,f,**growth)
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  guarded(W/'src').mkdir();raw=read(W/'stdmap_step091.rs');assert raw.count(b'    state.next()\n')==1 and raw.count(b'#[test]')==12
  guarded(W/'src/lib.rs').write_bytes(raw);guarded(W/'mutant.rs').write_bytes(raw.replace(b'    state.next()\n',b'    let _ = state.next();\n    None\n'))
  guarded(W/'Cargo.toml').write_text('[package]\nname="stdmap091"\nversion="0.0.0"\nedition="2024"\n[workspace]\n')
  guarded(W/'Cargo.lock').write_text('version = 4\n\n[[package]]\nname = "stdmap091"\nversion = "0.0.0"\n')
  native=read(P/'stdlib091-origins001/native-map.rs');analysis=read(P/'stdlib091-origins001/analysis-map.rs');assert native==analysis
  assert native.count(b'fn next(&mut self) -> Option<B> {\n        self.iter.next().map(&mut self.f)\n    }')==1
  guarded(W/'upstream-map.rs').write_bytes(native);guarded(W/'LICENSE-MIT').write_bytes(read(P/'stdlib091-origins001/LICENSE-MIT'))
  env={**os.environ,**tools['analysis_environment']};versions={}
  for label in ['native','analysis']:
   checked_tool(tools[label]['rustc']);_,out,err=capture(W,label+'-version',[tools[label]['rustc']['path'],'--version','--verbose'],env,expected={0},timeout=30);assert not err;versions[label]=out.decode()
  assert '48a229ceaefd4985c50990b14116b6d856af0985' in versions['native'] and '923c95cdf5ba65cea505aa2ea829f578e1506ed8' in versions['analysis']
  plan=dict(format='core038.stdmap091-source-plan.v1',native_baseline=quality['files_manifest'],source_hashes={n:sha(read(W/n)) for n in NAMES},frozen_hashes={n:sha(read(W/n)) for n in ['src/lib.rs','mutant.rs','Cargo.toml','Cargo.lock','upstream-map.rs','LICENSE-MIT']},upstream_file_equal=True,versions=versions,variants=VARIANTS,preflight=dict(usage=u,free=f,projection=growth),scope='Actual std::iter::Map input and std next call; no substitute Map or callback implementation. Source variants include additional real standard-library bodies, do not erase them. Native finite controls and extraction only until independently Lean checked.',whole_product_complete=False)
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');guarded(F/'inputs/stdmap-source091-binding001.json').write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n');sync_retained([W/'plan.json',W/'src/lib.rs',W/'mutant.rs',W/'Cargo.toml',W/'Cargo.lock',W/'upstream-map.rs',W/'LICENSE-MIT'],[W,W/'src']);print('Prepared actual std Map source probe.');return
 if mode!='run':raise ValueError('StdMapSourceMode')
 binding=json.loads(read(F/'inputs/stdmap-source091-binding001.json'));assert sha(read(W/'plan.json'))==binding['plan_sha256'];plan=json.loads(read(W/'plan.json'))
 for label,names in [('native',['rustc','cc']),('analysis',['rustc','cargo','charon','charon-driver','aeneas'])]:
  for name in names:checked_tool(tools[label][name])
 env={**os.environ,**tools['analysis_environment'],'CARGO_HOME':str(P/'cargo-home'),'CARGO_TARGET_DIR':str(W/'target'),'TMPDIR':str(P/'tmp')}
 env['RUSTFLAGS']=env.get('RUSTFLAGS','')+' -C linker-flavor=gcc -C link-arg=-fuse-ld=bfd'
 def sources():
  assert sha(read(W/'plan.json'))==binding['plan_sha256']
  for n,d in plan['source_hashes'].items():assert sha(read(W/n))==sha(read(F/'inputs'/n))==d
  for n,d in plan['frozen_hashes'].items():assert sha(read(W/n))==d
  verify(R,E,plan['native_baseline'])
 def action():
  native=[];rows=[]
  for label,source in [('correct',W/'src/lib.rs'),('mutant',W/'mutant.rs')]:
   binary=W/(label+'-tests.exe');flags=['--test',str(source),'--crate-name','stdmap091','--edition=2024','-Copt-level=1','-Cdebuginfo=0','-Cdebug-assertions=true','-Coverflow-checks=true','-Ccodegen-units=17','-Cembed-bitcode=no','-Clto=off','-Clinker='+tools['native']['cc']['path'],'-o',str(binary)]
   capture(W,label+'-build',[tools['native']['rustc']['path'],*flags],env,expected={0},timeout=180,file_limit_bytes=32*1024**2)
   result=capture(W,label+'-tests',[str(binary)],env,expected={0} if label=='correct' else {101},timeout=60)
   if label=='correct':assert b'12 passed; 0 failed' in result[1]
   else:assert b'FAILED' in result[1] and b'test result: FAILED' in result[1]
   native.append(dict(label=label,exit_code=result[0],binary=checked_file(binary)))
  try:
   for label,extra in plan['variants']:
    out=guarded(W/label);out.mkdir(mode=0o700)
    command=[tools['analysis']['charon']['path'],'cargo','--preset','aeneas','--sysroot','default','--error-on-warnings','--mir','promoted','--start-from','crate::map_step',*extra,'--dest-file',str(out/'stdmap091.llbc'),'--','--manifest-path',str(W/'Cargo.toml'),'--lib','--locked','--offline']
    code,stdout,stderr=capture(out,'charon',command,env,expected={0,1,2},timeout=180,file_limit_bytes=32*1024**2)
    row=dict(name=label,charon_exit_code=code,extra_options=extra,aeneas_exit_code=None,whole_product_complete=False);rows.append(row)
    if code!=0:continue
    ir=json.loads(read(out/'stdmap091.llbc'));assert ir['has_errors'] is False
    functions=ir['translated']['fun_decls'];steps=[f for f in functions if f and [p.get('Ident',[None])[0] for p in f['item_meta']['name'][:4]]==['core','iter','adapters','map'] and f['item_meta']['name'][-1].get('Ident',[None])[0]=='next'];assert len(steps)==1
    row.update(ir=checked_file(out/'stdmap091.llbc'),std_next_id=steps[0]['def_id'],std_next_body_kind=next(iter(steps[0]['body'])) if isinstance(steps[0]['body'],dict) else steps[0]['body'],function_count=sum(f is not None for f in functions),actual_options=ir['translated']['options'])
    if label=='opaque':assert row['std_next_body_kind']=='Opaque'
    else:assert row['std_next_body_kind']=='Structured'
    generated=guarded(out/'generated');generated.mkdir(mode=0o700)
    result=capture(out,'aeneas',[tools['analysis']['aeneas']['path'],'-backend','lean','-warnings-as-errors','-emit-json','-strict-joins','-split-files','-gen-lib-entry','-dest',str(generated),str(out/'stdmap091.llbc')],env,expected={0,1,2},timeout=180,file_limit_bytes=32*1024**2)
    row.update(aeneas_exit_code=result[0],generated_names=sorted(x.name for x in generated.iterdir()))
  finally:
   result=dict(format='core038.stdmap091-source-result.v1',native=native,variants=rows,upstream_file_equal=True,source_correspondence='unestablished',lean_kernel_check='not_run',whole_product_complete=False)
   guarded(W/'result.json').write_text(json.dumps(result,indent=2)+'\n');sync_retained([W/'result.json'],[W]);print(json.dumps(result))
  if any(r['charon_exit_code']!=0 or r['aeneas_exit_code']!=0 for r in rows):raise SystemExit(1)
 run_guarded(sources,action)
if __name__=='__main__':main()
