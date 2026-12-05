"""Focused actual-module clone checks; exclude unrelated incremental_proof tests explicitly."""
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
from clone_red085 import require_missing_workers
sha=lambda raw:hashlib.sha256(raw).hexdigest()

def main():
 mode,label=sys.argv[1:];assert label in ['red','green']
 C=P/'source-candidates'/('admission084loops001' if label=='red' else 'admission085clones001')
 attempt='002' if label=='red' else '001'
 W=P/('clone085-unit-'+label+attempt);binding=F/'inputs'/('clone085-unit-'+label+'-binding'+attempt+'.json')
 if mode=='prepare':
  assert not guarded(P/'active-tree.json').exists()
  allocation=select_allocation(F,'phase60');allocation_check(allocation)
  profile,digest=select_profile(F,'data-reserve3824');gate=GateRunner37(profile_path=profile,expected_sha=digest,allocation_path=allocation);gate.control_paths=(F,)
  usage,free=observe(gate);growth=dict(cache_growth=40*1024**2,temporary_growth=8*1024**2,evidence_growth=384*1024,data_growth=384*1024);admit(gate.limits,usage,free,**growth)
  quality=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,quality['files_manifest'])
  guarded(W).mkdir(mode=0o700,exist_ok=False)
  for name in ['clone_unit085.py','clone_checks085.rs','native_command082.py','admission_native081.py','admission_batch082.py','clone_red085.py']:guarded(W/name).write_bytes(read(F/'inputs'/name))
  origin=read(C/'crates/behavior-core/src/lib.rs').decode()
  assert origin.count('#[cfg(test)]\nmod incremental_proof;')==1
  root=origin.replace('#[cfg(test)]\nmod incremental_proof;','#[path = "'+str(W/'clone_checks085.rs')+'"]\nmod clone_checks085;')
  # Keep ordinary module resolution: the generated crate root is beside the
  # actual lib.rs. Compile as a check executable so unrelated cfg(test) modules
  # and their development dependencies do not alter this focused test boundary.
  root_path=guarded(C/'crates/behavior-core/src'/('clone085_'+label+attempt+'_test_root.rs'))
  tests=read(W/'clone_checks085.rs').decode()
  assert tests.count('#[test]')==4
  tests=tests.replace('#[test]\nfn ', 'pub(crate) fn ')
  guarded(W/'clone_checks085.rs').write_text(tests)
  root+='\nfn main() {\n'
  for name in ['clone_every_semantic_constructor_and_retained_metadata','clone_every_query_constructor_and_mutual_recursion','clone_every_wire_constructor_with_exact_serialization','clones_have_independent_recursive_storage']:
   root+='    clone_checks085::'+name+'();\n'
  root+='    println!("4 focused clone checks passed");\n}\n'
  with root_path.open('x') as output:output.write(root)
  guarded(W/'test-root.rs').write_text(root)
  subject=read(C/'candidate-subject.json');guarded(W/'candidate-subject.json').write_bytes(subject)
  deps=json.loads(read(P/'loop084-native001/plan.json'))
  plan=dict(format='core038.clone-unit085-plan.v1',label=label,candidate=str(C),native_baseline=quality['files_manifest'],candidate_subject_sha256=sha(subject),
   dependencies=deps['dependencies'],dependency_refs=deps['dependency_refs'],protected_libraries=deps['protected_libraries'],root_sha256=sha(root.encode()),
   original_lib_sha256=sha(origin.encode()),root_path=str(root_path),check_origin_sha256=sha(read(F/'inputs/clone_checks085.rs')),check_sha256=sha(read(W/'clone_checks085.rs')),source_hashes={name:sha(read(W/name)) for name in ['clone_unit085.py','native_command082.py','admission_native081.py','admission_batch082.py','clone_red085.py']},
   preflight=dict(usage=usage,free=free,projection=growth),scope='Actual complete private modules in a focused check executable; original #[test] attributes are replaced with direct calls. Ordinary cfg(test) modules are excluded. No full-suite or source theorem claim.',whole_product_complete=False)
  guarded(W/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');guarded(binding).write_text(json.dumps(dict(plan_sha256=sha(read(W/'plan.json'))))+'\n')
  sync_retained([W/'plan.json',W/'test-root.rs',W/'candidate-subject.json',*[W/name for name in plan['source_hashes']]],[W]);print('Focused clone '+label+' prepared.');return
 if mode!='run':raise ValueError('CloneUnitMode')
 expected=json.loads(read(binding))['plan_sha256'];assert sha(read(W/'plan.json'))==expected;plan=json.loads(read(W/'plan.json'));tools=json.loads(read(F/'inputs/tools.json'))['native']
 for key in ['rustc','cc']:checked_tool(tools[key])
 env=dict(os.environ,CARGO_PKG_VERSION='0.16.0',CARGO_MANIFEST_DIR=str(C/'crates/behavior-core'))
 def sources():
  assert sha(read(W/'plan.json'))==expected and sha(read(W/'test-root.rs'))==sha(read(Path(plan['root_path'])))==plan['root_sha256']
  assert sha(read(F/'inputs/clone_checks085.rs'))==plan['check_origin_sha256'] and sha(read(W/'clone_checks085.rs'))==plan['check_sha256']
  assert read(W/'clone_checks085.rs')==read(F/'inputs/clone_checks085.rs').replace(b'#[test]\nfn ',b'pub(crate) fn ')
  for name,digest in plan['source_hashes'].items():assert sha(read(W/name))==sha(read(F/'inputs'/name))==digest
  subject=checked_subject(read(W/'candidate-subject.json'),read(C/'candidate-subject.json'),plan['candidate_subject_sha256'])
  for row in subject['files']:assert sha(read(C/row['path']))==row['candidate_sha256']
  for row in [*plan['dependency_refs'],*plan['protected_libraries']]:assert checked_file(Path(row['path']))==row
  verify(R,E,plan['native_baseline'])
 def action():
  binary=guarded(W/'clone-tests.exe');argv=[tools['rustc']['path'],str(plan['root_path']),'--edition=2024','-Copt-level=1','-Cdebuginfo=0','-Cdebug-assertions=true','-Coverflow-checks=true','-Ccodegen-units=17','-Ctarget-cpu=x86-64','-Cembed-bitcode=no','-Clto=off','-Clinker='+tools['cc']['path'],'-Ldependency='+str(P/'target/debug/deps'),'-o',str(binary)]
  for name,path in sorted(plan['dependencies'].items()):argv+=['--extern',name+'='+path]
  status,out,err=capture(W,'build',argv,env,expected={1} if label=='red' else {0},timeout=900,file_limit_bytes=48*1024**2)
  if label=='red':
   require_missing_workers(status,err)
   assert not binary.exists()
  else:
   _,out,_=capture(W,'tests',[str(binary)],env,expected={0},timeout=180)
   assert b'4 focused clone checks passed' in out
  result=dict(format='core038.clone-unit085-result.v1',label=label,compiler_exit=status,missing_worker_red=label=='red',focused_tests=4 if label=='green' else 0,
   plan_sha256=expected,source_correspondence='unestablished',whole_product_complete=False)
  guarded(W/'result.json').write_text(json.dumps(result,indent=2)+'\n');sync_retained([W/'result.json'],[W]);print(json.dumps(result))
 run_guarded(sources,action)
if __name__=='__main__':main()
