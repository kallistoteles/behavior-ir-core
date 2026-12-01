"""Fresh concrete expression-model checks under the existing source/resource fence."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from model_gate import tools,replace_once
name=sys.argv[1];mode=sys.argv[2] if len(sys.argv)>2 else 'smoke';case=sys.argv[3] if len(sys.argv)>3 else 'baseline'
assert name.replace('-','').isalnum() and mode in ['smoke','proof'] and case in ['baseline','benign','and-wrong','derived-capture','legacy-phase','stale-state','skip-candidate','wrong-root','axiom-root']
config=tools();sdk=guarded(Path(config['sdk']));plan=json.loads(read(guarded(F/'inputs/expression-model-001.json')))
work=guarded(P/'expression-model-checks'/name);work.mkdir(mode=0o700,parents=True,exist_ok=False)
for source,target in [(Path(__file__),'controller.py'),(F/'inputs/expression-model-001.json','plan.json')]:guarded(work/target).write_bytes(read(guarded(source)))
if mode=='proof':guarded(work/'roots.json').write_bytes(read(guarded(F/'inputs/expression-model-roots.json')))
project=guarded(work/'project');compiled=guarded(work/'compiled');project.mkdir();compiled.mkdir()
env=dict(os.environ);env.update(config['environment']);env.update(LEAN_PATH=str(compiled),LEAN_NUM_THREADS='1',MALLOC_ARENA_MAX='2');env.pop('LD_PRELOAD',None)
rows=[]
for module in plan['model_modules']:
 relative=module.replace('.','/')+'.lean';source=guarded(F/'model'/relative)
 if not source.exists():continue
 raw=read(source)
 if module=='Core038.Expressions' and case=='benign':raw+=b'\n-- Benign changed expression source.\n'
 if module=='Core038.Expressions':
  text=raw.decode()
  if case=='and-wrong':text=replace_once(text,'Core038.Relational.anyAll false (fun (operand','Core038.Relational.anyAll true (fun (operand')
  if case=='derived-capture':text=replace_once(text,'evaluate {context with env := inner} .normal body','evaluate context .normal body')
  if case=='legacy-phase':text=replace_once(text,'let phase := if context.current then context.phase else Phase.before','let phase := context.phase')
  if case=='stale-state':text=replace_once(text,'match context.phase with | .before => context.before | .after => context.after','context.before')
  if case=='skip-candidate':text=replace_once(text,'let per := fun row => evaluate (candidateContext context row) .normal body','let per := fun (_ : References.Row) => evaluate context .normal body')
  raw=text.encode()
 if module=='Core038.ExpressionLaws' and case in ['wrong-root','axiom-root']:
  text=raw.decode();start=text.index('theorem normal_literal');end=text.index('theorem all_false_skips_suffix',start)
  replacement='theorem normal_literal : True := by trivial\n\n'
  if case=='axiom-root':replacement='axiom injectedExpression : ∀ (context : Context) (info : Info) (value : RawValue), evaluate context .normal (.node info (.literal value)) = ⟨Except.ok value, [Event.computed info context.phase .normal value]⟩\ntheorem normal_literal (context : Context) (info : Info) (value : RawValue) : evaluate context .normal (.node info (.literal value)) = ⟨Except.ok value, [Event.computed info context.phase .normal value]⟩ := injectedExpression context info value\n\n'
  raw=(text[:start]+replacement+text[end:]).encode()
 target=guarded(project/relative);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
 rows.append({'module':module,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
guarded(work/'subject.json').write_text(json.dumps({'format':'core038.expression-model-subject.v1','case':case,'mode':mode,'sources':rows,'controller_sha256':hashlib.sha256(read(guarded(Path(__file__)))).hexdigest(),'plan_sha256':hashlib.sha256(read(guarded(F/'inputs/expression-model-001.json'))).hexdigest(),'native_correspondence':'unestablished','whole_model_complete':False},indent=2)+'\n')
if mode=='proof':
 from check_proofs import check_declared_proof_v2
 guarded(project/'lakefile.toml').write_text('name = "core038_expressions"\nversion = "0.0.0"\n')
 roots=json.loads(read(guarded(F/'inputs/expression-model-roots.json')))
 result=check_declared_proof_v2(project=project,compiled=compiled,sdk=sdk,backend=project,env=env,modules=plan['model_modules'],roots=roots,expected_files={row['module']:row['sha256']for row in rows},out=guarded(work/'check'),kernel_mode='selected-root-literal-replay-v2')
 assert case in ['baseline','benign'];print(json.dumps({'status':result['status'],'roots':len(roots),'native_correspondence':'unestablished'}));raise SystemExit(0)
for row in rows:
 module=row['module'];relative=module.replace('.','/')+'.lean';out=guarded(compiled/(module.replace('.','/')+'.olean'));out.parent.mkdir(parents=True,exist_ok=True)
 argv=[str(sdk/'bin/lean'),'-j1','-s131072','-M4096','-R',str(project),'-o',str(out),str(project/relative)]
 child=subprocess.run(argv,env=env,cwd=project,capture_output=True,timeout=300)
 for suffix,raw in [('.stdout.txt',child.stdout),('.stderr.txt',child.stderr)]:guarded(work/(module+suffix)).write_bytes(raw)
 guarded(work/(module+'.command.json')).write_text(json.dumps({'argv':argv,'exit_code':child.returncode})+'\n')
 if child.returncode:print(child.stdout.decode(errors='replace'));print(child.stderr.decode(errors='replace'));raise SystemExit(child.returncode)
assert case in ['baseline','benign'];print(json.dumps({'status':'independent_expression_model_elaborated_only','modules':len(rows),'native_correspondence':'unestablished'}))
