"""Fresh independent migration-model checks within the existing source/resource fence."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from model_gate import tools,replace_once
name=sys.argv[1];mode=sys.argv[2]if len(sys.argv)>2 else'smoke';case=sys.argv[3]if len(sys.argv)>3 else'baseline'
assert name.replace('-','').isalnum()and mode in ['smoke','proof']and case in ['baseline','benign','schema-order','skip-retire','skip-source-checks','ignore-requirements','sequential-fields','omit-unchanged','count-first','skip-globals','drop-used','wrong-root','axiom-root']
config=tools();sdk=guarded(Path(config['sdk']));plan_path=guarded(F/'inputs/migration-model-001.json');plan=json.loads(read(plan_path))
work=guarded(P/'migration-model-checks'/name);work.mkdir(mode=0o700,parents=True,exist_ok=False)
for source,target in [(Path(__file__),'controller.py'),(plan_path,'plan.json')]:guarded(work/target).write_bytes(read(guarded(source)))
project=guarded(work/'project');compiled=guarded(work/'compiled');project.mkdir();compiled.mkdir()
env=dict(os.environ);env.update(config['environment']);env.update(LEAN_PATH=str(compiled),LEAN_NUM_THREADS='1',MALLOC_ARENA_MAX='2');env.pop('LD_PRELOAD',None)
rows=[]
for module in plan['model_modules']:
 relative=module.replace('.','/')+'.lean';source=guarded(F/'model'/relative)
 if not source.exists():continue
 raw=read(source)
 if module=='Core038.Migrations':
  text=raw.decode()
  if case=='benign':text+='\n-- Benign changed migration source.\n'
  if case=='schema-order':
   text=replace_once(text,'set_option maxRecDepth 8192','set_option maxRecDepth 8192\nset_option linter.unusedVariables false\nset_option linter.unusedSimpArgs false')
   text=replace_once(text,
   'if source.schema ≠ m.sourceSchema ∨ target.schema ≠ m.targetSchema then .error (refuse .schemaMismatch)\n  else if source.behavior ≠ m.sourceBehavior ∨ target.behavior ≠ m.targetBehavior then .error (refuse .behaviorMismatch)',
   'if source.behavior ≠ m.sourceBehavior ∨ target.behavior ≠ m.targetBehavior then .error (refuse .behaviorMismatch)\n  else if source.schema ≠ m.sourceSchema ∨ target.schema ≠ m.targetSchema then .error (refuse .schemaMismatch)')
  if case=='skip-retire':text=replace_once(text,'if !retired.isEmpty then','if false then')
  if case=='skip-source-checks':text=replace_once(text,'match firstViolation source.program world with','match (none : Option Violation) with')
  if case=='ignore-requirements':text=replace_once(text,'(m.requirements.mergeSort ruleLe)','([] : List Rule)')
  if case=='sequential-fields':text=replace_once(text,'transformFields target key old ctx rest (setField fields name value)',
   'transformFields target key {old with fields := setField old.fields name value} {ctx with env := setEnv ctx.env "old" (.entity (eraseFields (setField old.fields name value)))} rest (setField fields name value)')
  if case=='omit-unchanged':text=replace_once(text,'match firstViolation target.program child with',
   'match firstViolation target.program {child with rows := entities.filterMap (fun entry => if entry.migrated then some entry.row else none)} with')
  if case=='count-first':text=replace_once(text,'keys.take 10,keys.length,cause','keys.take 10,min 1 keys.length,cause')
  if case=='skip-globals':text=replace_once(text,'(globalFailures p world).head?.map (fun first => ⟨first.name,[],first.cause,some first.info⟩)','none')
  if case=='drop-used':text=replace_once(text,'⟨product.entities.map (·.row),before.used⟩','⟨product.entities.map (·.row),(product.entities.map (·.row)).map (·.key)⟩')
  if case in ['wrong-root','axiom-root']:
   start=text.index('theorem finish_used');end=text.index('theorem schema_mismatch',start)
   replacement='theorem finish_used : True := by trivial\n'
   if case=='axiom-root':replacement="""axiom injectedMigrationUsed : ∀ (before : References.State) (result : Except Refusal Product),
  (finish before result).world.used = before.used
theorem finish_used (before : References.State) (result : Except Refusal Product) :
  (finish before result).world.used = before.used := injectedMigrationUsed before result
"""
   text=text[:start]+replacement+text[end:]
  raw=text.encode()
 target=guarded(project/relative);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
 rows.append({'module':module,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
guarded(work/'subject.json').write_text(json.dumps({'format':'core038.migration-model-subject.v1','case':case,'mode':mode,'sources':rows,'controller_sha256':hashlib.sha256(read(guarded(Path(__file__)))).hexdigest(),'plan_sha256':hashlib.sha256(read(plan_path)).hexdigest(),'native_correspondence':'unestablished','whole_model_complete':False},indent=2)+'\n')
if mode=='proof':
 from check_proofs import check_declared_proof_v2
 roots_path=guarded(F/'inputs/migration-model-roots.json');guarded(work/'roots.json').write_bytes(read(roots_path))
 roots=json.loads(read(roots_path));guarded(project/'lakefile.toml').write_text('name = "core038_migrations"\nversion = "0.0.0"\n')
 result=check_declared_proof_v2(project=project,compiled=compiled,sdk=sdk,backend=project,env=env,modules=plan['model_modules'],roots=roots,expected_files={row['module']:row['sha256']for row in rows},out=guarded(work/'check'),kernel_mode='selected-root-literal-replay-v2')
 print(json.dumps({'status':result['status'],'roots':len(roots),'native_correspondence':'unestablished'}));raise SystemExit(0)
for row in rows:
 module=row['module'];relative=module.replace('.','/')+'.lean';out=guarded(compiled/(module.replace('.','/')+'.olean'));out.parent.mkdir(parents=True,exist_ok=True)
 argv=[str(sdk/'bin/lean'),'-j1','-s131072','-M4096','-R',str(project),'-o',str(out),str(project/relative)]
 try:child=subprocess.run(argv,env=env,cwd=project,capture_output=True,timeout=300)
 except subprocess.TimeoutExpired as error:
  for suffix,raw in [('.stdout.txt',error.stdout or b''),('.stderr.txt',error.stderr or b'')]:guarded(work/(module+suffix)).write_bytes(raw)
  guarded(work/(module+'.command.json')).write_text(json.dumps({'argv':argv,'exit_code':None,'inner_timeout_seconds':300})+'\n')
  raise SystemExit('ModelElaborationInnerTimeout:'+module)
 for suffix,raw in [('.stdout.txt',child.stdout),('.stderr.txt',child.stderr)]:guarded(work/(module+suffix)).write_bytes(raw)
 guarded(work/(module+'.command.json')).write_text(json.dumps({'argv':argv,'exit_code':child.returncode})+'\n')
 if child.returncode:print(child.stdout.decode(errors='replace'));print(child.stderr.decode(errors='replace'));raise SystemExit(child.returncode)
print(json.dumps({'status':'independent_migration_model_elaborated_only','modules':len(rows),'native_correspondence':'unestablished'}))
