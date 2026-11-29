"""Execute existing exact-type/axiom/default-kernel checker on frozen real-source roots."""
import hashlib,json,os,sys
from pathlib import Path
sys.dont_write_bytecode=True
R=Path('/data/repos/behavior-ir-core-033');sys.path.insert(0,str(R/'experiments/kernel037'))
from runner import F,read,guarded
from check_proofs import check_declared_proof_v2
P=Path('/var/tmp/behavior-ir-core036-v2/w038');I=F/'inputs/recovery-001'
def main():
 name=sys.argv[1];case=sys.argv[2] if len(sys.argv)>2 else 'baseline'
 if not name.replace('-','').isalnum():raise ValueError('Name')
 work=guarded(P/'checks'/name);work.mkdir(parents=True,exist_ok=False)
 project=work/'project';compiled=work/'compiled';project.mkdir();compiled.mkdir()
 source=Path(__file__).parent/'proofs/Equality.lean'
 equality=read(source).decode()
 if case=='weakened':
  start=equality.index('theorem id_eq_exact');equality=equality[:start]+'theorem id_eq_exact : True := by trivial\nend Core037Proof\n'
 elif case=='axiom':
  start=equality.index('theorem id_eq_exact');equality=equality[:start]+'''axiom cheated (a b : core037_kernel.Id) :
    core037_kernel.id_eq a b = Aeneas.Std.Result.ok (decide (bytes a = bytes b))
theorem id_eq_exact (a b : core037_kernel.Id) :
    core037_kernel.id_eq a b = Aeneas.Std.Result.ok (decide (bytes a = bytes b)) := cheated a b
end Core037Proof
'''
 kernel=F/'evidence/extraction-final/Kernel.lean'
 if case in ['wrong-source','benign-source']:kernel=P/'controls'/case/'generated/Kernel.lean'
 (project/'Kernel.lean').write_bytes(read(kernel));(project/'Equality.lean').write_text(equality)
 tools=json.loads(read(F/'inputs/tools.json'));sdk=P/'sdk/lean-4.36.0-rc2-linux';env=dict(os.environ);sd=json.loads(read(P/'sdk-result.json'));env.update(sd['environment']);env['LEAN_PATH']=str(compiled);env['LEAN_NUM_THREADS']='1';env.pop('LD_PRELOAD',None)
 modules=['Kernel','Equality'];expected={n:hashlib.sha256(read(project/(n+'.lean'))).hexdigest() for n in modules};roots=json.loads(read(I/'expected-small-roots.json'))
 if case=='post-freeze-source':
  with (project/'Equality.lean').open('a') as f:f.write('\n-- Unauthorized post-freeze change control.\n')
 if case=='missing-dependency':(project/'Kernel.lean').unlink()
 (work/'subject.json').write_text(json.dumps({'case':case,'source_files':expected,'roots':roots,'rust_source_sha256':hashlib.sha256(read(P/'controls'/case/'kernel.rs' if case in ['wrong-source','benign-source'] else R/'experiments/kernel037/src/lib.rs')).hexdigest(),'sdk_archive_sha256':sd['archive_sha256']},sort_keys=True)+'\n')
 result=check_declared_proof_v2(project=project,compiled=compiled,sdk=sdk,backend=Path(tools['backend']),env=env,modules=modules,roots=roots,expected_files=expected,out=work/'check',kernel_mode='selected-root-literal-replay-v2')
 print(json.dumps({'case':case,'status':result['status'],'result_path':str(work/'check/result.json')}))
if __name__=='__main__':main()
