"""Focused actual-module encoding comparison with an unchanged public serializer."""
import hashlib,json,os,re,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from source_manifest import verify
from admission_native081 import checked_file,checked_tool,checked_subject,checked_corpus
from admission_batch082 import run_guarded
from native_command082 import capture
from retention_io068 import sync_retained
sha=lambda raw:hashlib.sha256(raw).hexdigest()
NAMES=['admission_json_unit086.py','admission_json_checks086.rs','native_command082.py','admission_native081.py','admission_batch082.py']

def main():
 mode,label=sys.argv[1:];assert label in ['red','green','mutant']
 roots={'red':'admission085clones001','green':'admission086json001','mutant':'admission086jsonmutant001'}
 C=P/'source-candidates'/roots[label];W=P/('json086-unit-'+label+'001');binding=F/'inputs'/('json086-unit-'+label+'-binding001.json')
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists()
  allocation=select_allocation(F,'phase60');allocation_check(allocation)
  profile,digest=select_profile(F,'data-reserve3824');gate=GateRunner37(profile_path=profile,expected_sha=digest,allocation_path=allocation);gate.control_paths=(F,)
  usage,free=observe(gate);growth=dict(cache_growth=(16 if label=='red' else 40)*1024**2,temporary_growth=8*1024**2,evidence_growth=384*1024,data_growth=384*1024);admit(gate.limits,usage,free,**growth)
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  guarded(W).mkdir(mode=0o700,exist_ok=False)
  for name in NAMES:guarded(W/name).write_bytes(read(F/'inputs'/name))
  origin=read(C/'crates/behavior-core/src/lib.rs').decode();assert origin.count('#[cfg(test)]\nmod incremental_proof;')==1
  root=origin.replace('#[cfg(test)]\nmod incremental_proof;','#[path = "'+str(W/'admission_json_checks086.rs')+'"]\nmod json_checks086;')
  original_checks=read(W/'admission_json_checks086.rs');tests=original_checks.decode()
  functions=re.findall(r'^#\[test\]\nfn (\w+)\(',tests,re.M);assert len(functions)==5
  tests=tests.replace('#[test]\nfn ','pub(crate) fn ');guarded(W/'admission_json_checks086.rs').write_text(tests)
  root+='\nfn main() {\n'+''.join('    json_checks086::'+name+'();\n' for name in functions)+'    println!("5 focused admission JSON checks passed");\n}\n'
  root_path=guarded(C/'crates/behavior-core/src'/('json086_'+label+'001_root.rs'))
  with root_path.open('x') as output:output.write(root)
  guarded(W/'test-root.rs').write_text(root)
  subject=read(C/'candidate-subject.json');guarded(W/'candidate-subject.json').write_bytes(subject)
  deps=json.loads(read(P/'clone085-native001/plan.json'));corpus=read(P/'clone085-native001/corpus.json');checked_corpus(corpus,deps['corpus']);guarded(W/'corpus.json').write_bytes(corpus)
  plan=dict(format='core038.admission-json-unit086-plan.v1',label=label,candidate=str(C),native_baseline=quality['files_manifest'],candidate_subject_sha256=sha(subject),
   dependencies=deps['dependencies'],dependency_refs=deps['dependency_refs'],protected_libraries=deps['protected_libraries'],root_sha256=sha(root.encode()),root_path=str(root_path),
   check_origin_sha256=sha(original_checks),check_sha256=sha(tests.encode()),corpus_sha256=sha(corpus),corpus=deps['corpus'],
   source_hashes={name:sha(read(W/name)) for name in NAMES if name!='admission_json_checks086.rs'},
   preflight=dict(usage=usage,free=free,projection=growth),scope='Actual modules in a focused executable, original test attributes replaced by direct calls. Ordinary cfg(test) modules excluded. The oracle is unchanged public serde serialization, including every complete JSON field. Finite checks do not prove generic source correspondence or qualify complete orchestration.',whole_product_complete=False)
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');guarded(binding).write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n')
  sync_retained([W/'plan.json',W/'test-root.rs',root_path,W/'candidate-subject.json',W/'corpus.json',*[W/name for name in NAMES]],[W,root_path.parent]);print('Focused JSON '+label+' prepared.');return
 if mode!='run':raise ValueError('AdmissionJsonUnitMode')
 expected=json.loads(read(binding))['plan_sha256'];assert sha(read(W/'plan.json'))==expected;plan=json.loads(read(W/'plan.json'));tools=json.loads(read(F/'inputs/tools.json'))['native']
 for key in ['rustc','cc']:checked_tool(tools[key])
 env=dict(os.environ,CARGO_PKG_VERSION='0.16.0',CARGO_MANIFEST_DIR=str(C/'crates/behavior-core'),CORE086_CORPUS=str(W/'corpus.json'))
 def sources():
  assert sha(read(W/'plan.json'))==expected and sha(read(W/'test-root.rs'))==sha(read(Path(plan['root_path'])))==plan['root_sha256']
  assert sha(read(F/'inputs/admission_json_checks086.rs'))==plan['check_origin_sha256'] and sha(read(W/'admission_json_checks086.rs'))==plan['check_sha256']
  assert read(W/'admission_json_checks086.rs')==read(F/'inputs/admission_json_checks086.rs').replace(b'#[test]\nfn ',b'pub(crate) fn ')
  for name,digest in plan['source_hashes'].items():assert sha(read(W/name))==sha(read(F/'inputs'/name))==digest
  subject=checked_subject(read(W/'candidate-subject.json'),read(C/'candidate-subject.json'),plan['candidate_subject_sha256'])
  for row in subject['files']:assert sha(read(C/row['path']))==row['candidate_sha256']
  assert sha(read(W/'corpus.json'))==plan['corpus_sha256'];checked_corpus(read(W/'corpus.json'),plan['corpus'])
  for row in [*plan['dependency_refs'],*plan['protected_libraries']]:assert checked_file(Path(row['path']))==row
  verify(R,E,plan['native_baseline'])
 def action():
  binary=guarded(W/('checks.rmeta' if label=='red' else 'json-checks.exe'))
  argv=[tools['rustc']['path'],str(plan['root_path']),'--edition=2024','-Copt-level=1','-Cdebuginfo=0','-Cdebug-assertions=true','-Coverflow-checks=true','-Ccodegen-units=17','-Ctarget-cpu=x86-64','-Cembed-bitcode=no','-Clto=off','-Clinker='+tools['cc']['path'],'-Ldependency='+str(P/'target/debug/deps'),'-o',str(binary)]
  if label=='red':argv+=['--emit=metadata']
  for name,path in sorted(plan['dependencies'].items()):argv+=['--extern',name+'='+path]
  status,out,err=capture(W,'build',argv,env,expected={1} if label=='red' else {0},timeout=900,file_limit_bytes=48*1024**2)
  if label=='red':
   assert type(status) is int and status==1
   assert len(re.findall(rb'^error\[',err,re.M))==1 and b'error[E0433]' in err and b'could not find `admission_json` in `wire`' in err and b'aborting due to 1 previous error' in err
   assert not binary.exists()
  else:
   _,out,err=capture(W,'checks',[str(binary)],env,expected={101} if label=='mutant' else {0},timeout=180)
   if label=='mutant':assert b'complete pre-admission representation differs' in err
   else:assert b'5 focused admission JSON checks passed' in out
  result=dict(format='core038.admission-json-unit086-result.v1',label=label,compiler_exit=status,missing_module_red=label=='red',focused_checks=5 if label=='green' else 0,
   compiled_mutation_rejected=label=='mutant',plan_sha256=expected,source_correspondence='unestablished',whole_product_complete=False)
  guarded(W/'result.json').write_text(json.dumps(result,indent=2)+'\n');sync_retained([W/'result.json'],[W]);print(json.dumps(result))
 run_guarded(sources,action)
if __name__=='__main__':main()
