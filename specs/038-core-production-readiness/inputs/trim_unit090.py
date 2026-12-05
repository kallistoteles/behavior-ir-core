"""Focused actual decimal/exact module prefixes with test-only child access."""
import hashlib,json,os,re,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from source_manifest import verify
from admission_native081 import checked_file,checked_tool,checked_subject
from admission_batch082 import run_guarded
from native_command082 import capture
from retention_io068 import sync_retained
sha=lambda b:hashlib.sha256(b).hexdigest()
NAMES=['trim_unit090.py','decimal_trim_checks090.rs','exact_trim_checks090.rs','trim_checks090_main.rs','native_command082.py','admission_native081.py','admission_batch082.py']
def main():
 mode,label=sys.argv[1:];assert label in ['red','green'];C=P/'source-candidates'/('admission089callbacks001' if label=='red' else 'admission090zeros001');W=P/('trim090-unit-'+label+'001');binding=F/'inputs'/('trim090-unit-'+label+'-binding001.json')
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists();guarded(W).mkdir(mode=0o700,exist_ok=False)
  for n in NAMES:guarded(W/n).write_bytes(read(F/'inputs'/n))
  a=select_allocation(F,'phase62');allocation_check(a);profile,digest=select_profile(F,'data-reserve3824');gate=GateRunner37(profile_path=profile,expected_sha=digest,allocation_path=a);gate.control_paths=(F,);usage,free=observe(gate);growth=dict(cache_growth=(4 if label=='red' else 24)*1024**2,temporary_growth=8*1024**2,evidence_growth=384*1024,data_growth=384*1024);admit(gate.limits,usage,free,**growth)
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest']);subject=read(C/'candidate-subject.json');guarded(W/'candidate-subject.json').write_bytes(subject)
  paths={};prefixes={}
  for module in ['decimal','exact']:
   raw=read(C/('crates/behavior-core/src/'+module+'.rs'));facade=raw+b'\n#[path = "'+str(W/(module+'_trim_checks090.rs')).encode()+b'"]\nmod trim_checks090;\npub(crate) fn run_trim_checks() -> usize { trim_checks090::run() }\n'
   p=guarded(W/(module+'-facade.rs'));p.write_bytes(facade);paths[module]=str(p);prefixes[module]=dict(bytes=len(raw),sha256=sha(raw),facade_sha256=sha(facade))
  root=read(W/'trim_checks090_main.rs').replace(b'@DECIMAL@',paths['decimal'].encode()).replace(b'@EXACT@',paths['exact'].encode());guarded(W/'main.rs').write_bytes(root)
  deps=json.loads(read(P/'callback089-native001/plan.json'));plan=dict(format='core038.trim090-unit-plan.v1',label=label,candidate=str(C),candidate_subject_sha256=sha(subject),native_baseline=quality['files_manifest'],prefixes=prefixes,root_sha256=sha(root),dependencies=deps['dependencies'],dependency_refs=deps['dependency_refs'],protected_libraries=deps['protected_libraries'],source_hashes={n:sha(read(W/n)) for n in NAMES},preflight=dict(usage=usage,free=free,projection=growth),scope='Only actual decimal/exact module byte prefixes, with test-only child modules/accessors appended to independent facades. Unchanged original parser/formatter copied into tests as oracles. Does not qualify whole primary Core library, source correspondence or all orchestration.',whole_product_complete=False)
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');guarded(binding).write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n');sync_retained([W/'plan.json',W/'main.rs',W/'candidate-subject.json',*[W/n for n in NAMES],*[Path(p) for p in paths.values()]],[W]);print('Focused trim '+label+' prepared.');return
 assert mode=='run';expected=json.loads(read(binding))['plan_sha256'];assert sha(read(W/'plan.json'))==expected;plan=json.loads(read(W/'plan.json'));tools=json.loads(read(F/'inputs/tools.json'))['native']
 for key in ['rustc','cc']:checked_tool(tools[key])
 def sources():
  assert sha(read(W/'plan.json'))==expected and sha(read(W/'main.rs'))==plan['root_sha256']
  for n,digest in plan['source_hashes'].items():assert sha(read(W/n))==sha(read(F/'inputs'/n))==digest
  subj=checked_subject(read(W/'candidate-subject.json'),read(C/'candidate-subject.json'),plan['candidate_subject_sha256'])
  for row in subj['files']:assert sha(read(C/row['path']))==row['candidate_sha256']
  for module,row in plan['prefixes'].items():
   raw=read(C/('crates/behavior-core/src/'+module+'.rs'));facade=read(W/(module+'-facade.rs'));assert (len(raw),sha(raw),sha(facade))==(row['bytes'],row['sha256'],row['facade_sha256']) and facade.startswith(raw)
  for row in [*plan['dependency_refs'],*plan['protected_libraries']]:assert checked_file(Path(row['path']))==row
  verify(R,E,plan['native_baseline'])
 def action():
  binary=W/('checks.rmeta' if label=='red' else 'checks.exe');argv=[tools['rustc']['path'],str(W/'main.rs'),'--edition=2024','-Copt-level=1','-Cdebuginfo=0','-Cdebug-assertions=true','-Coverflow-checks=true','-Ccodegen-units=17','-Ctarget-cpu=x86-64','-Cembed-bitcode=no','-Clto=off','-Adead_code','-Clinker='+tools['cc']['path'],'-Ldependency='+str(P/'target/debug/deps'),'-o',str(binary)]
  if label=='red':argv+=['--emit=metadata']
  for n,path in sorted(plan['dependencies'].items()):argv+=['--extern',n+'='+path]
  status,out,err=capture(W,'build',argv,dict(os.environ),expected={1} if label=='red' else {0},timeout=180,file_limit_bytes=32*1024**2)
  counts={}
  if label=='red':
   assert len(re.findall(rb'^error\[E0425\]',err,re.M))==2 and b'significant_len' in err and b'fraction_end' in err and b'aborting due to 2 previous errors' in err
  else:
   assert b'warning:' not in err
   _,out,err=capture(W,'checks',[str(binary)],dict(os.environ),expected={0},timeout=180)
   matched=re.search(rb'zero trim checks passed: decimal=(\d+) exact=(\d+)',out);assert matched;counts=dict(decimal_comparisons=int(matched[1]),exact_comparisons=int(matched[2]));assert counts==dict(decimal_comparisons=5902,exact_comparisons=25217)
  result=dict(format='core038.trim090-unit-result.v1',label=label,compiler_exit=status,actual_missing_helper_red=label=='red',counts=counts,scope=plan['scope'],source_correspondence='unestablished',whole_product_complete=False);guarded(W/'result.json').write_text(json.dumps(result,indent=2)+'\n');sync_retained([W/'result.json'],[W]);print(json.dumps(result))
 run_guarded(sources,action)
if __name__=='__main__':main()
