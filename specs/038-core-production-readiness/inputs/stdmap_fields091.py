"""Select actual std Map fields and next; retain all real transitive dependencies."""
import hashlib,json,os,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');W=P/'typing-extractions/stdmap091fields001';ORIGIN=P/'typing-extractions/stdmap091source001'
NAMES=['stdmap_fields091.py','native_command082.py','admission_native081.py','admission_batch082.py']
PATTERN='core::iter::adapters::map::{impl core::iter::traits::iterator::Iterator for _}::next'
VARIANTS=[('source-fields',['--include','core::iter::adapters::map::Map']),('source-fields-mut',['--include','core::iter::adapters::map::Map','--monomorphize-mut=except-types'])]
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
def main():
 mode=sys.argv[1];tools=json.loads(read(F/'inputs/tools.json'))
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists();guarded(W).mkdir(mode=0o700,parents=True,exist_ok=False)
  for n in NAMES:guarded(W/n).write_bytes(read(F/'inputs'/n))
  guarded(W/'source-before.json').write_text(json.dumps({n:sha(read(W/n)) for n in NAMES})+'\n');sync_retained([W/n for n in NAMES]+[W/'source-before.json'],[W])
  a=select_allocation(F,'phase62');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
  u,f=observe(g);growth=dict(cache_growth=8*1024**2,temporary_growth=8*1024**2,evidence_growth=384*1024,data_growth=384*1024);admit(g.limits,u,f,**growth)
  require_closed(json.loads(read(E/'stdmap091-source001/receipt.json')),json.loads(read(E/'stdmap091-source001-source-after.json')),{1})
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  guarded(W/'src').mkdir()
  for name in ['src/lib.rs','Cargo.toml','Cargo.lock']:guarded(W/name).write_bytes(read(ORIGIN/name))
  native=read(ORIGIN/'result.json');nd=json.loads(native);assert [r['exit_code'] for r in nd['native']]==[0,101]
  for r in nd['native']:assert checked_file(Path(r['binary']['path']))==r['binary']
  guarded(W/'native-precondition.json').write_bytes(native)
  plan=dict(format='core038.stdmap091-fields-plan.v1',native_baseline=quality['files_manifest'],source_hashes={n:sha(read(W/n)) for n in NAMES},frozen_hashes={n:sha(read(W/n)) for n in ['src/lib.rs','Cargo.toml','Cargo.lock','native-precondition.json']},origin_source_sha256=sha(read(ORIGIN/'src/lib.rs')),native_precondition_sha256=sha(native),include_pattern=PATTERN,variants=VARIANTS,preflight=dict(usage=u,free=f,projection=growth),scope='Same actual std wrapper/12 finite tests and mutant as source001; no new native run claimed. Only narrower positive include pattern; no opacity/exclusion/check weakening. Still no proof acceptance until independently Lean checked.',whole_product_complete=False)
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');guarded(F/'inputs/stdmap-fields091-binding001.json').write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n');sync_retained([W/'plan.json',W/'src/lib.rs',W/'Cargo.toml',W/'Cargo.lock',W/'native-precondition.json'],[W,W/'src']);print('Prepared exact actual std Map next selection.');return
 if mode!='run':raise ValueError('StdMapExactMode')
 binding=json.loads(read(F/'inputs/stdmap-fields091-binding001.json'));assert sha(read(W/'plan.json'))==binding['plan_sha256'];plan=json.loads(read(W/'plan.json'))
 for name in ['rustc','cargo','charon','charon-driver','aeneas']:checked_tool(tools['analysis'][name])
 env={**os.environ,**tools['analysis_environment'],'CARGO_HOME':str(P/'cargo-home'),'CARGO_TARGET_DIR':str(W/'target'),'TMPDIR':str(P/'tmp')};env['RUSTFLAGS']=env.get('RUSTFLAGS','')+' -C linker-flavor=gcc -C link-arg=-fuse-ld=bfd'
 def sources():
  assert sha(read(W/'plan.json'))==binding['plan_sha256']
  for n,d in plan['source_hashes'].items():assert sha(read(W/n))==sha(read(F/'inputs'/n))==d
  for n,d in plan['frozen_hashes'].items():assert sha(read(W/n))==d
  assert sha(read(ORIGIN/'src/lib.rs'))==plan['origin_source_sha256'] and sha(read(ORIGIN/'result.json'))==plan['native_precondition_sha256'];verify(R,E,plan['native_baseline'])
 def action():
  rows=[]
  try:
   for label,extra in plan['variants']:
    out=guarded(W/label);out.mkdir(mode=0o700)
    command=[tools['analysis']['charon']['path'],'cargo','--preset','aeneas','--sysroot','default','--error-on-warnings','--mir','promoted','--start-from','crate::map_step','--include',plan['include_pattern'],*extra,'--dest-file',str(out/'stdmap091.llbc'),'--','--manifest-path',str(W/'Cargo.toml'),'--lib','--locked','--offline']
    code,stdout,stderr=capture(out,'charon',command,env,expected={0,1,2},timeout=180,file_limit_bytes=32*1024**2);row=dict(name=label,charon_exit_code=code,aeneas_exit_code=None);rows.append(row)
    if code!=0:continue
    ir=json.loads(read(out/'stdmap091.llbc'));assert ir['has_errors'] is False
    fs=ir['translated']['fun_decls'];steps=[f for f in fs if f and [p.get('Ident',[None])[0] for p in f['item_meta']['name'][:4]]==['core','iter','adapters','map'] and f['item_meta']['name'][-1].get('Ident',[None])[0]=='next'];assert len(steps)==1 and 'Structured' in steps[0]['body']
    maps=[t for t in ir['translated']['type_decls'] if t and t['item_meta']['name'][-1].get('Ident',[None])[0]=='Map'];assert len(maps)==1 and isinstance(maps[0]['kind'],dict) and 'Struct' in maps[0]['kind'] and [field['name'] for field in maps[0]['kind']['Struct']]==['iter','f']
    row.update(std_map_fields=['iter','f'],ir=checked_file(out/'stdmap091.llbc'),std_next_id=steps[0]['def_id'],std_next_body_kind='Structured',function_count=sum(f is not None for f in fs),actual_options=ir['translated']['options'])
    generated=guarded(out/'generated');generated.mkdir(mode=0o700)
    result=capture(out,'aeneas',[tools['analysis']['aeneas']['path'],'-backend','lean','-warnings-as-errors','-emit-json','-strict-joins','-split-files','-gen-lib-entry','-dest',str(generated),str(out/'stdmap091.llbc')],env,expected={0,1,2},timeout=180,file_limit_bytes=32*1024**2);row.update(aeneas_exit_code=result[0],generated_names=sorted(x.name for x in generated.iterdir()))
  finally:
   result=dict(format='core038.stdmap091-fields-result.v1',variants=rows,source_correspondence='unestablished',lean_kernel_check='not_run',native_precondition_sha256=plan['native_precondition_sha256'],whole_product_complete=False);guarded(W/'result.json').write_text(json.dumps(result,indent=2)+'\n');sync_retained([W/'result.json'],[W]);print(json.dumps(result))
  if any(r['charon_exit_code']!=0 or r['aeneas_exit_code']!=0 for r in rows):raise SystemExit(1)
 run_guarded(sources,action)
if __name__=='__main__':main()
