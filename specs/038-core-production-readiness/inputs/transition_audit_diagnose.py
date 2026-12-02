"""Diagnose expected-type comparison using closed imports; never proof acceptance."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from model_gate import tools
from phase_profile_logic import require_closed
config=tools();sdk=guarded(Path(config['sdk']));base=guarded(P/'transition-model-checks/proof2')
require_closed(json.loads(read(guarded(F/'evidence/transition-model-proof002/receipt.json'))),json.loads(read(guarded(F/'evidence/transition-model-proof002-source-after.json'))),{1})
sha=lambda raw:hashlib.sha256(raw).hexdigest()
subject=json.loads(read(guarded(base/'subject.json')))
imports=[]
for row in subject['sources']:
 relative=row['module'].replace('.','/')
 for source in [F/'model'/(relative+'.lean'),base/'project'/(relative+'.lean')]:assert sha(read(guarded(source)))==row['sha256']
 p=guarded(base/'compiled'/(relative+'.olean'));raw=read(p);imports.append({'path':str(p),'bytes':len(raw),'sha256':sha(raw)})
name=sys.argv[1];assert name.replace('-','').isalnum()
work=guarded(P/'transition-audit-diagnosis'/name);work.mkdir(mode=0o700,parents=True,exist_ok=False)
guarded(work/'controller.py').write_bytes(read(guarded(Path(__file__))))
roots=json.loads(read(guarded(F/'inputs/transition-model-roots.json')));original_roots=json.loads(read(guarded(base/'roots.json')));assert [(r['id'],r['declaration'])for r in roots]==[(r['id'],r['declaration'])for r in original_roots]
row=next(r for r in roots if r['id']=='TC030')
source='import Core038.TransitionChecks\nimport Lean\nopen Lean Elab Command Term Meta\nelab "#inspect_transition_type" : command => do\n  let report ← liftTermElabM do\n    let actual ← getConstInfo ``'+row['declaration']+'\n    let expected ← elabTerm (← `('+row['expected_type']+')) none\n    let expected ← instantiateMVars expected\n    pure s!"ACTUAL {reprStr actual.type}\\nEXPECTED {reprStr expected}\\nSTRUCTURALLY_EQUAL {actual.type == expected}"\n  liftIO <| IO.println report\n#inspect_transition_type\n'
p=guarded(work/'Inspect.lean');p.write_text(source)
env=dict(os.environ);env.update(config['environment']);env.update(LEAN_PATH=str(base/'compiled'),LEAN_NUM_THREADS='1',MALLOC_ARENA_MAX='2');env.pop('LD_PRELOAD',None)
argv=[str(sdk/'bin/lean'),'-j1','-s131072','-M4096',str(p)]
child=subprocess.run(argv,env=env,cwd=work,capture_output=True,timeout=120)
for name,raw in [('stdout.txt',child.stdout),('stderr.txt',child.stderr)]:guarded(work/name).write_bytes(raw)
for entry in imports:assert sha(read(guarded(Path(entry['path']))))==entry['sha256']
guarded(work/'result.json').write_text(json.dumps({'format':'core038.transition-audit-diagnosis.v1','purpose':'Diagnostic only: cached imports cannot establish proof acceptance','argv':argv,'exit_code':child.returncode,'imports':imports,'expected_root':row,'diagnostic_catalog_sha256':sha(read(guarded(F/'inputs/transition-model-roots.json'))),'imported_subject_catalog_sha256':sha(read(guarded(base/'roots.json')))},indent=2)+'\n')
print(child.stdout.decode(errors='replace'));print(child.stderr.decode(errors='replace'));raise SystemExit(child.returncode)
