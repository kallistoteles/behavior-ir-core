"""Standalone per-method diagnostics for all retained Iterator names plus two modeled controls."""
import hashlib,json,os,resource,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');W=P/'typing-extractions/iterator091matrix001'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from phase_profile_logic import require_closed
from admission_native081 import checked_tool,checked_file
from native_command082 import capture
from retention_io068 import sync_retained
SOURCE='''pub fn next(values: &[u32]) -> Option<&u32> { values.iter().next() }
pub fn chain(values: &[u32]) -> Option<&u32> { values.iter().chain(values.iter()).next() }
pub fn zip(values: &[u32]) -> Option<(&u32, &u32)> { values.iter().zip(values.iter()).next() }
pub fn map(values: &[u32]) -> Option<u32> { values.iter().map(|value| *value).next() }
pub fn filter(values: &[u32]) -> Option<&u32> { values.iter().filter(|value| **value > 0).next() }
pub fn filter_map(values: &[u32]) -> Option<u32> { values.iter().filter_map(|value| if *value > 0 { Some(*value) } else { None }).next() }
pub fn enumerate(values: &[u32]) -> Option<(usize, &u32)> { values.iter().enumerate().next() }
pub fn skip(values: &[u32]) -> Option<&u32> { values.iter().skip(1).next() }
pub fn collect(values: &[u32]) -> Vec<&u32> { values.iter().collect() }
pub fn all(values: &[u32]) -> bool { values.iter().all(|value| *value > 0) }
pub fn any(values: &[u32]) -> bool { values.iter().any(|value| *value > 0) }
pub fn rev(values: &[u32]) -> Option<&u32> { values.iter().rev().next() }
pub fn cloned(values: &[u32]) -> Option<u32> { values.iter().cloned().next() }
pub fn step_by(values: &[u32]) -> Option<&u32> { values.iter().step_by(2).next() }
pub fn take(values: &[u32]) -> Option<&u32> { values.iter().take(2).next() }
'''
METHODS=['next','chain','zip','map','filter','filter_map','enumerate','skip','collect','all','any','rev','cloned','step_by','take']
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 mode=sys.argv[1]
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists()
  a=select_allocation(F,'phase62');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
  u,f=observe(g);growth=dict(cache_growth=32*1024**2,temporary_growth=16*1024**2,evidence_growth=384*1024,data_growth=384*1024);admit(g.limits,u,f,**growth)
  guarded(W).mkdir(mode=0o700,parents=True,exist_ok=False)
  for name in ['iterator_matrix091.py','native_command082.py','admission_native081.py']:guarded(W/name).write_bytes(read(F/'inputs'/name))
  guarded(W/'src').mkdir();guarded(W/'src/lib.rs').write_text(SOURCE)
  guarded(W/'Cargo.toml').write_text('[package]\nname="iterator091"\nversion="0.0.0"\nedition="2024"\n[workspace]\n')
  guarded(W/'Cargo.lock').write_text('version = 4\n\n[[package]]\nname = "iterator091"\nversion = "0.0.0"\n')
  plan=dict(format='core038.iterator091-matrix-plan.v1',usage=u,free=f,projection=growth,sources={n:sha(read(W/n)) for n in ['iterator_matrix091.py','native_command082.py','admission_native081.py','src/lib.rs','Cargo.toml','Cargo.lock']},whole_product_complete=False)
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');sync_retained([W/n for n in plan['sources']]+[W/'plan.json'],[W,W/'src']);print('Prepared standalone Iterator diagnostic.');return
 if mode!='run':raise ValueError('IteratorReproMode')
 plan=json.loads(read(W/'plan.json'));tools=json.loads(read(F/'inputs/tools.json'))
 for name in ['charon','charon-driver','cargo','rustc','aeneas']:checked_tool(tools['analysis'][name])
 for name,digest in plan['sources'].items():assert sha(read(W/name))==digest
 require_closed(json.loads(read(E/'iterator090-diagnostic001/receipt.json')),json.loads(read(E/'iterator090-diagnostic001-source-after.json')),{0})
 env={**os.environ,**tools['analysis_environment'],'CARGO_HOME':str(P/'cargo-home'),'CARGO_TARGET_DIR':str(W/'target'),'TMPDIR':str(P/'tmp')}
 env['RUSTFLAGS']=env.get('RUSTFLAGS','')+' -C linker-flavor=gcc -C link-arg=-fuse-ld=bfd'
 rows=[]
 for name in METHODS:
  out=guarded(W/name);out.mkdir(mode=0o700)
  command=[tools['analysis']['charon']['path'],'cargo','--preset','aeneas','--sysroot','default','--error-on-warnings','--mir','promoted','--start-from','crate::'+name,'--dest-file',str(out/'iterator091.llbc'),'--','--manifest-path',str(W/'Cargo.toml'),'--lib','--locked','--offline']
  capture(out,'charon',command,env,expected={0},timeout=120,file_limit_bytes=32*1024**2)
  raw=read(out/'iterator091.llbc');ir=json.loads(raw);assert ir['has_errors'] is False
  constrained=[]
  for t in ir['translated']['trait_decls']:
   if not t:continue
   for m in t['methods']:
    if m and m['params']['trait_type_constraints']:constrained.append(dict(trait=t['item_meta']['name'],method=m['skip_binder']['name'],constraints=m['params']['trait_type_constraints']))
  generated=guarded(out/'generated');generated.mkdir(mode=0o700)
  result=capture(out,'aeneas',[tools['analysis']['aeneas']['path'],'-backend','lean','-warnings-as-errors','-emit-json','-strict-joins','-split-files','-gen-lib-entry','-dest',str(generated),str(out/'iterator091.llbc')],env,expected={0,1,2},timeout=120)
  rows.append(dict(name=name,ir=checked_file(out/'iterator091.llbc'),constrained_methods=constrained,aeneas_exit_code=result[0],internal_error=b'Internal error' in result[1],signature_sanity_check=b'SymbolicToPureTypes.translate_fun_sigs' in result[2],generated_names=sorted(x.name for x in generated.iterdir()),diagnostic_lines=[line for line in result[1].decode().splitlines() if 'Error' in line][:4]))
 for name,digest in plan['sources'].items():assert sha(read(W/name))==digest
 result=dict(format='core038.iterator091-matrix-result.v1',rows=rows,source_correspondence='unestablished',whole_product_complete=False)
 guarded(W/'result.json').write_text(json.dumps(result,indent=2)+'\n');sync_retained([W/'result.json'],[W]);print(json.dumps(result))
if __name__=='__main__':main()
