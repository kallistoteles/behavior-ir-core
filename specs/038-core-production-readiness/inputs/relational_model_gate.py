"""Fresh independent relational checks; supplied body meanings remain explicit inputs."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from model_gate import tools,replace_once
name=sys.argv[1];case=sys.argv[2] if len(sys.argv)>2 else 'baseline';mode=sys.argv[3] if len(sys.argv)>3 else 'smoke'
assert name.replace('-','').isalnum() and case in ['baseline','benign','skip-right','eager-fold','late-overflow','forget-seen','reverse-extreme','wrong-root','axiom-root'] and mode in ['smoke','proof']
config=tools();sdk=guarded(Path(config['sdk']));plan=json.loads(read(guarded(F/'inputs/relational-model-001.json')))
work=guarded(P/'relational-model-checks'/name);work.mkdir(mode=0o700,parents=True,exist_ok=False)
for source,target in [(Path(__file__),'controller.py'),(F/'inputs/relational-model-001.json','plan.json')]:guarded(work/target).write_bytes(read(guarded(source)))
if mode=='proof':guarded(work/'roots.json').write_bytes(read(guarded(F/'inputs/relational-model-roots.json')))
project=guarded(work/'project');compiled=guarded(work/'compiled');project.mkdir();compiled.mkdir()
env=dict(os.environ);env.update(config['environment']);env.update(LEAN_PATH=str(compiled),LEAN_NUM_THREADS='1',MALLOC_ARENA_MAX='2');env.pop('LD_PRELOAD',None)
rows=[]
for module in plan['model_modules']:
 relative=module.replace('.','/')+'.lean';source=guarded(F/'model'/relative)
 if not source.exists():continue
 raw=read(source)
 if module=='Core038.Relational':
  text=raw.decode()
  if case=='benign':text+='\n-- Benign changed relational model source.\n'
  if case=='skip-right':text=replace_once(text,'Sequencing.bind (accepts b candidate) (fun y => Sequencing.pure (setBoolean op x y))','if x then Sequencing.pure true else Sequencing.bind (accepts b candidate) (fun y => Sequencing.pure (setBoolean op x y))')
  if case=='eager-fold':text=replace_once(text,'if value = want then Sequencing.pure want else anyAll want body rest','if value = want then Sequencing.bind (anyAll want body rest) (fun _ => Sequencing.pure want) else anyAll want body rest')
  if case=='late-overflow':text=replace_once(text,'checkedInt (acc + value)','Except.ok (acc + value)')
  if case=='forget-seen':text=replace_once(text,'uniqueFrom (value :: seen) body rest','uniqueFrom seen body rest')
  if case=='reverse-extreme':text=replace_once(text,'if minimum then decide (value.2 < previous.2)','if minimum then decide (previous.2 < value.2)')
  if case in ['wrong-root','axiom-root']:
   start=text.index('theorem anyAll_empty');end=text.index('theorem anyAll_stops',start)
   replacement='theorem anyAll_empty : True := by trivial\n\n'
   if case=='axiom-root':replacement='axiom injectedRelational : ∀ (ε event α : Type) (want : Bool) (body : α → Evaluation ε event Bool), anyAll want body [] = Sequencing.pure (!want)\ntheorem anyAll_empty (ε event α : Type) (want : Bool) (body : α → Evaluation ε event Bool) : anyAll want body [] = Sequencing.pure (!want) := injectedRelational ε event α want body\n\n'
   text=text[:start]+replacement+text[end:]
  raw=text.encode()
 target=guarded(project/relative);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
 rows.append({'module':module,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
guarded(work/'subject.json').write_text(json.dumps({'format':'core038.relational-model-subject.v1','case':case,'mode':mode,'sources':rows,'controller_sha256':hashlib.sha256(read(guarded(Path(__file__)))).hexdigest(),'plan_sha256':hashlib.sha256(read(guarded(F/'inputs/relational-model-001.json'))).hexdigest(),'native_correspondence':'unestablished','whole_model_complete':False},indent=2)+'\n')
if mode=='proof':
 from check_proofs import check_declared_proof_v2
 guarded(project/'lakefile.toml').write_text('name = "core038_relational"\nversion = "0.0.0"\n')
 roots=json.loads(read(guarded(F/'inputs/relational-model-roots.json')))
 result=check_declared_proof_v2(project=project,compiled=compiled,sdk=sdk,backend=project,env=env,modules=plan['model_modules'],roots=roots,expected_files={row['module']:row['sha256']for row in rows},out=guarded(work/'check'),kernel_mode='selected-root-literal-replay-v2')
 assert case in ['baseline','benign'];print(json.dumps({'status':result['status'],'roots':len(roots),'case':case,'native_correspondence':'unestablished'}));raise SystemExit(0)
for row in rows:
 module=row['module'];relative=module.replace('.','/')+'.lean';out=guarded(compiled/(module.replace('.','/')+'.olean'));out.parent.mkdir(parents=True,exist_ok=True)
 argv=[str(sdk/'bin/lean'),'-j1','-s131072','-M4096','-R',str(project),'-o',str(out),str(project/relative)]
 child=subprocess.run(argv,env=env,cwd=project,capture_output=True,timeout=300)
 for suffix,raw in [('.stdout.txt',child.stdout),('.stderr.txt',child.stderr)]:guarded(work/(module+suffix)).write_bytes(raw)
 guarded(work/(module+'.command.json')).write_text(json.dumps({'argv':argv,'exit_code':child.returncode})+'\n')
 if child.returncode:print(child.stdout.decode(errors='replace'));print(child.stderr.decode(errors='replace'));raise SystemExit(child.returncode)
assert case in ['baseline','benign'];print(json.dumps({'status':'independent_model_elaborated_only','case':case,'modules':len(rows),'native_correspondence':'unestablished'}))
