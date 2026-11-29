"""Existing exact-type/axiom/fresh-kernel checker, with frozen source/control inputs."""
import hashlib,json,os,sys
from pathlib import Path
sys.dont_write_bytecode=True
R=Path('/data/repos/behavior-ir-core-033');sys.path.insert(0,str(R/'experiments/kernel037'))
from runner import F,read,guarded
from check_proofs import check_declared_proof_v2
P=Path('/var/tmp/behavior-ir-core036-v2/w038');I=F/'inputs/recovery-001'
def main():
 name=sys.argv[1];case=sys.argv[2] if len(sys.argv)>2 else 'baseline';scope=sys.argv[3] if len(sys.argv)>3 else 'small'
 if not name.replace('-','').isalnum() or scope not in ['small','core']:raise ValueError('Subject')
 work=guarded(P/'checks'/name);work.mkdir(parents=True,exist_ok=False)
 project=work/'project';compiled=work/'compiled';project.mkdir();compiled.mkdir()
 modules=['Kernel','Equality'] if scope=='small' else ['Kernel','Model','Equality','Representation','ModelLaws','Execution','Transition','ProofRoot']
 roots=json.loads(read(I/'expected-small-roots.json' if scope=='small' else F/'inputs/expected-roots.json'))
 root_module=modules[-1];source=Path(__file__).parent/'proofs'
 native_case=case in ['wrong-source','benign-source'] or (P/'controls'/case/'result.json').exists()
 kernel=P/'controls'/case/'generated/Kernel.lean' if native_case else F/'evidence/extraction-final/Kernel.lean'
 (project/'Kernel.lean').write_bytes(read(kernel))
 for module in modules[1:]:
  text=read(source/(module+'.lean')).decode()
  if module==root_module and case in ['weakened','axiom']:
   target='id_eq_exact' if scope=='small' else 'finish_complete_exact'
   start=text.index('theorem '+target)
   if case=='weakened':text=text[:start]+f'theorem {target} : True := by trivial\nend Core037Proof\n'
   else:
    expected=next(r['expected_type'] for r in roots if r['declaration']=='Core037Proof.'+target)
    text=text[:start]+f'axiom cheated : ({expected})\ntheorem {target} : ({expected}) := cheated\nend Core037Proof\n'
  (project/(module+'.lean')).write_text(text)
 tools=json.loads(read(F/'inputs/tools.json'));sdk=P/'sdk/lean-4.36.0-rc2-linux';env=dict(os.environ);sd=json.loads(read(P/'sdk-result.json'));env.update(sd['environment']);env['LEAN_PATH']=str(compiled);env['LEAN_NUM_THREADS']='1';env.pop('LD_PRELOAD',None)
 expected={n:hashlib.sha256(read(project/(n+'.lean'))).hexdigest() for n in modules}
 if case=='post-freeze-source':
  with (project/(root_module+'.lean')).open('a') as f:f.write('\n-- Unauthorized post-freeze change control.\n')
 if case=='missing-dependency':(project/'Kernel.lean').unlink()
 native_source=P/'controls'/case/'kernel.rs' if native_case else R/'experiments/kernel037/src/lib.rs'
 (work/'subject.json').write_text(json.dumps({'case':case,'scope':scope,'source_files':expected,'roots':roots,'rust_source_sha256':hashlib.sha256(read(native_source)).hexdigest(),'sdk_archive_sha256':sd['archive_sha256']},sort_keys=True)+'\n')
 result=check_declared_proof_v2(project=project,compiled=compiled,sdk=sdk,backend=Path(tools['backend']),env=env,modules=modules,roots=roots,expected_files=expected,out=work/'check',kernel_mode='selected-root-literal-replay-v2')
 print(json.dumps({'case':case,'scope':scope,'status':result['status'],'result_path':str(work/'check/result.json')}))
if __name__=='__main__':main()
