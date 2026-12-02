"""Independent evaluation-typing boundary checks under the existing supervisor."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from model_gate import tools
name=sys.argv[1];mode=sys.argv[2] if len(sys.argv)>2 else 'smoke';case=sys.argv[3] if len(sys.argv)>3 else 'baseline'
assert name.replace('-','').isalnum() and mode in ['smoke','proof'] and case in ['baseline','benign','wrong-root','axiom-root','wrong-shape','wrong-evaluation']
config=tools();sdk=guarded(Path(config['sdk']));plan=json.loads(read(F/'inputs/evaluation-typing-001.json'))
work=guarded(P/'evaluation-typing-checks'/name);work.mkdir(mode=0o700,parents=True,exist_ok=False)
project=guarded(work/'project');compiled=guarded(work/'compiled');project.mkdir();compiled.mkdir()
rows=[]
for module in plan['model_modules']:
 relative=module.replace('.','/')+'.lean';raw=read(guarded(F/'model'/relative))
 if module=='Core038.EvaluationTyping':
  text=raw.decode()
  if case=='benign':text+='\n-- Benign changed source; recheck every expected root.\n'
  if case=='wrong-shape':
   old='| some scale => n.underlying == .decimal && decide (scale ≤ 28)';assert text.count(old)==1;text=text.replace(old,'| some scale => decide (scale ≤ 28)',1)
  if case in ['wrong-root','axiom-root']:
   start=text.index('theorem typing_alone_not_type_safety :');end=text.index('\nend Core038.EvaluationTyping',start)
   statement=text[start+len('theorem typing_alone_not_type_safety :'):text.index(' := by',start)]
   replacement='theorem typing_alone_not_type_safety : True := by trivial\n'
   if case=='axiom-root':replacement='axiom injectedTyping :'+statement+'\ntheorem typing_alone_not_type_safety :'+statement+' := injectedTyping\n'
   text=text[:start]+replacement+text[end:]
  raw=text.encode()
 if module=='Core038.Expressions' and case=='wrong-evaluation':
  text=raw.decode();start=text.index('      | .wrap arg => finish');end=text.index('      | .rescale arg rounding =>',start)
  text=text[:start]+'      | .wrap _ => finish context info mode (Sequencing.pure (.boolean false))\n'+text[end:];raw=text.encode()
 target=guarded(project/relative);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
 rows.append({'module':module,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
guarded(work/'controller.py').write_bytes(read(Path(__file__)))
guarded(work/'plan.json').write_bytes(read(F/'inputs/evaluation-typing-001.json'))
guarded(work/'subject.json').write_text(json.dumps({'format':'core038.evaluation-typing-subject.v1','mode':mode,'case':case,'sources':rows,'controller_sha256':hashlib.sha256(read(Path(__file__))).hexdigest(),'sdk_archive_sha256':config['archive_sha256'],'native_correspondence':'unestablished','whole_model_complete':False},indent=2)+'\n')
env=dict(os.environ);env.update(config['environment']);env.update(LEAN_PATH=str(compiled),LEAN_NUM_THREADS='1',MALLOC_ARENA_MAX='2');env.pop('LD_PRELOAD',None)
if mode=='proof':
 from check_proofs import check_declared_proof_v2
 guarded(project/'lakefile.toml').write_text('name = "core038_evaluation_typing"\nversion = "0.0.0"\n')
 roots=json.loads(read(F/'inputs/evaluation-typing-roots.json'));guarded(work/'roots.json').write_bytes(read(F/'inputs/evaluation-typing-roots.json'))
 result=check_declared_proof_v2(project=project,compiled=compiled,sdk=sdk,backend=project,env=env,modules=plan['model_modules'],roots=roots,expected_files={row['module']:row['sha256'] for row in rows},out=guarded(work/'check'),kernel_mode='selected-root-literal-replay-v2')
 print(json.dumps({'status':result['status'],'case':case,'roots':len(roots),'native_correspondence':'unestablished','whole_model_complete':False}));raise SystemExit(0)
for row in rows:
 module=row['module'];relative=module.replace('.','/')+'.lean';output=guarded(compiled/(module.replace('.','/')+'.olean'));output.parent.mkdir(parents=True,exist_ok=True)
 argv=[str(sdk/'bin/lean'),'-j1','-s131072','-M4096','-R',str(project),'-o',str(output),str(project/relative)]
 child=subprocess.run(argv,env=env,cwd=project,capture_output=True,timeout=300)
 for suffix,raw in [('.stdout.txt',child.stdout),('.stderr.txt',child.stderr)]:guarded(work/(module+suffix)).write_bytes(raw)
 guarded(work/(module+'.command.json')).write_text(json.dumps({'argv':argv,'exit_code':child.returncode})+'\n')
 if child.returncode:
  print(child.stdout.decode(errors='replace'));print(child.stderr.decode(errors='replace'));raise SystemExit(child.returncode)
print(json.dumps({'status':'independent_evaluation_typing_elaborated_only','modules':len(rows),'native_correspondence':'unestablished','whole_model_complete':False}))
