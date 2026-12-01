"""Fresh independent reference-model elaboration; native correspondence remains open."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from model_gate import tools,replace_once
name=sys.argv[1];assert name.replace('-','').isalnum()
case=sys.argv[2] if len(sys.argv)>2 else 'baseline'
mode=sys.argv[3] if len(sys.argv)>3 else 'smoke'
assert case in ['baseline','benign','wrong-target','omit-incoming','forget-used','wrong-root','axiom-root'] and mode in ['smoke','proof']
config=tools();sdk=guarded(Path(config['sdk']));plan=json.loads(read(guarded(F/'inputs/reference-model-001.json')))
work=guarded(P/'reference-model-checks'/name);work.mkdir(mode=0o700,parents=True,exist_ok=False)
guarded(work/'controller.py').write_bytes(read(guarded(Path(__file__))))
guarded(work/'plan.json').write_bytes(read(guarded(F/'inputs/reference-model-001.json')))
if mode=='proof':guarded(work/'roots.json').write_bytes(read(guarded(F/'inputs/reference-model-roots.json')))
project=guarded(work/'project');compiled=guarded(work/'compiled');project.mkdir();compiled.mkdir()
env=dict(os.environ);env.update(config['environment']);env.update(LEAN_PATH=str(compiled),LEAN_NUM_THREADS='1',MALLOC_ARENA_MAX='2');env.pop('LD_PRELOAD',None)
rows=[]
for module in plan['model_modules']:
 relative=module.replace('.','/')+'.lean';source=guarded(F/'model'/relative)
 # Do not synthesize a missing implementation or skip its import failure.
 if not source.exists():continue
 raw=read(source)
 if module=='Core038.References':
  text=raw.decode()
  if case=='benign':text+='\n-- Benign changed independent reference source.\n'
  if case=='wrong-target':text=replace_once(text,'.ok ⟨entity, id⟩','.ok ⟨entity, id ++ "-wrong"⟩')
  if case=='omit-incoming':text=replace_once(text,'(allEdges schema state).map (fun edges => edges.filter (fun edge => decide (edge.target = target)))','(allEdges schema state).map (fun edges => edges.filter (fun edge => decide (edge.target = target) && false))')
  if case=='forget-used':text=replace_once(text,'{state with rows := state.rows.filter (fun row => decide (row.key ≠ key))}','{state with rows := state.rows.filter (fun row => decide (row.key ≠ key)), used := state.used.filter (fun previous => decide (previous ≠ key))}')
  if case in ['wrong-root','axiom-root']:
   start=text.index('theorem missing_reference_field');end=text.index('theorem unknown_entity_error',start)
   replacement='theorem missing_reference_field : True := by trivial\n\n'
   if case=='axiom-root':replacement='axiom injectedReference : ∀ (source : Identity) (decl : ReferenceDecl), decodeReference source decl none = Except.error ⟨source, decl.field, Cause.missingField⟩\ntheorem missing_reference_field (source : Identity) (decl : ReferenceDecl) : decodeReference source decl none = Except.error ⟨source, decl.field, Cause.missingField⟩ := injectedReference source decl\n\n'
   text=text[:start]+replacement+text[end:]
  raw=text.encode()
 target=guarded(project/relative);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
 rows.append({'module':module,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
guarded(work/'subject.json').write_text(json.dumps({'format':'core038.reference-model-subject.v1','case':case,'mode':mode,'sources':rows,'controller_sha256':hashlib.sha256(read(guarded(Path(__file__)))).hexdigest(),'plan_sha256':hashlib.sha256(read(guarded(F/'inputs/reference-model-001.json'))).hexdigest(),'sdk_archive_sha256':config['archive_sha256'],'native_correspondence':'unestablished','whole_model_complete':False},indent=2)+'\n')
if mode=='proof':
 from check_proofs import check_declared_proof_v2
 guarded(project/'lakefile.toml').write_text('name = "core038_references"\nversion = "0.0.0"\n')
 roots=json.loads(read(guarded(F/'inputs/reference-model-roots.json')))
 result=check_declared_proof_v2(project=project,compiled=compiled,sdk=sdk,backend=project,env=env,modules=plan['model_modules'],roots=roots,expected_files={row['module']:row['sha256']for row in rows},out=guarded(work/'check'),kernel_mode='selected-root-literal-replay-v2')
 assert case in ['baseline','benign']
 print(json.dumps({'status':result['status'],'roots':len(roots),'case':case,'native_correspondence':'unestablished','whole_model_complete':False}));raise SystemExit(0)
for row in rows:
 module=row['module'];relative=module.replace('.','/')+'.lean';out=guarded(compiled/(module.replace('.','/')+'.olean'));out.parent.mkdir(parents=True,exist_ok=True)
 argv=[str(sdk/'bin/lean'),'-j1','-s131072','-M4096','-R',str(project),'-o',str(out),str(project/relative)]
 child=subprocess.run(argv,env=env,cwd=project,capture_output=True,timeout=300)
 for suffix,raw in [('.stdout.txt',child.stdout),('.stderr.txt',child.stderr)]:guarded(work/(module+suffix)).write_bytes(raw)
 guarded(work/(module+'.command.json')).write_text(json.dumps({'argv':argv,'exit_code':child.returncode})+'\n')
 if child.returncode:
  print(child.stdout.decode(errors='replace'));print(child.stderr.decode(errors='replace'));raise SystemExit(child.returncode)
assert case in ['baseline','benign']
print(json.dumps({'status':'independent_model_elaborated_only','modules':len(rows),'case':case,'native_correspondence':'unestablished','whole_model_complete':False}))
