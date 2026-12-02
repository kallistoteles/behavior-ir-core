"""Fresh independent operation-typing checks under the existing source/resource fence."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from model_gate import tools,replace_once
name=sys.argv[1];mode=sys.argv[2] if len(sys.argv)>2 else 'smoke';case=sys.argv[3] if len(sys.argv)>3 else 'baseline'
assert name.replace('-','').isalnum() and mode in ['smoke','proof'] and case in ['baseline','benign','survivor','singleton-bool','ignore-permission','unit-hash-only','erase-exact-unit','wrong-argument-type','truncate-arguments','forge-annotation','migration-bypass','untyped-members','mixed-query','wrong-root','axiom-root']
config=tools();sdk=guarded(Path(config['sdk']));plan=json.loads(read(guarded(F/'inputs/operation-typing-001.json')))
work=guarded(P/'operation-typing-checks'/name);work.mkdir(mode=0o700,parents=True,exist_ok=False)
for source,target in [(Path(__file__),'controller.py'),(F/'inputs/operation-typing-001.json','plan.json')]:guarded(work/target).write_bytes(read(guarded(source)))
if mode=='proof':guarded(work/'roots.json').write_bytes(read(guarded(F/'inputs/operation-typing-roots.json')))
project=guarded(work/'project');compiled=guarded(work/'compiled');project.mkdir();compiled.mkdir()
env=dict(os.environ);env.update(config['environment']);env.update(LEAN_PATH=str(compiled),LEAN_NUM_THREADS='1',MALLOC_ARENA_MAX='2');env.pop('LD_PRELOAD',None)
rows=[]
for module in plan['model_modules']:
 relative=module.replace('.','/')+'.lean';source=guarded(F/'model'/relative)
 if not source.exists():continue
 raw=read(source)
 if module=='Core038.OperationTyping':
  text=raw.decode()
  if case=='benign':text+='\n-- Benign changed operation typing source.\n'
  if case=='survivor':text+='\n-- Surviving changed-source canary.\n'
  if case=='singleton-bool':text=replace_once(text,'if operands.length >= 2 &&','if operands.length >= 1 &&')
  if case=='ignore-permission':
   text=replace_once(text,'if n.operations.add then','if true then')
   text=replace_once(text,'if !x.operations.add then','if false then')
  if case=='unit-hash-only':
   assert text.count('if x ≠ y then')==3
   text=replace_once(text,'if x = y then','if x.digest = y.digest then').replace('if x ≠ y then','if x.digest ≠ y.digest then')
  if case=='erase-exact-unit':text=replace_once(text,'| .unwrap, [.exact _] => some (.error .lossyConversion)','| .unwrap, [.exact _] => some (.ok (.decimal, [.keep]))')
  if case in ['wrong-root','axiom-root']:
   start=text.index('theorem allOf_arity');end=text.index('theorem some_exact_rejected',start)
   replacement='theorem allOf_arity : True := by trivial\n\n'
   if case=='axiom-root':replacement='axiom injectedOperation : infer .allOf [] = Except.error Code.typeMismatch\ntheorem allOf_arity : infer .allOf [] = Except.error Code.typeMismatch := injectedOperation\n\n'
   text=text[:start]+replacement+text[end:]
  raw=text.encode()
 if module=='Core038.NormalizedTyping':
  text=raw.decode()
  if case=='wrong-argument-type':text=replace_once(text,'(lookup scope actual == some ty) &&','(lookup scope actual == some ty || lookup scope actual != none) &&')
  if case=='truncate-arguments':text=replace_once(text,'| _, _ => false','| _, _ => true')
  if case=='forge-annotation':text=replace_once(text,'(bound : lookup scope name = some info.ty)','(bound : True)')
  if case=='migration-bypass':text=replace_once(text,'(allowed : flags.migration = true) (argument : arg.info.ty = .option info.ty)','(allowed : True) (argument : arg.info.ty = .option info.ty)')
  if case=='untyped-members':text=replace_once(text,'(members : MemberValues program kind)','(members : True)')
  if case=='mixed-query':text=replace_once(text,'(rightEntity : b.info.entity = info.entity)','(rightEntity : True)')
  raw=text.encode()
 target=guarded(project/relative);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
 rows.append({'module':module,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()})
guarded(work/'subject.json').write_text(json.dumps({'format':'core038.operation-typing-subject.v1','case':case,'mode':mode,'sources':rows,'controller_sha256':hashlib.sha256(read(guarded(Path(__file__)))).hexdigest(),'plan_sha256':hashlib.sha256(read(guarded(F/'inputs/operation-typing-001.json'))).hexdigest(),'native_correspondence':'unestablished','whole_model_complete':False},indent=2)+'\n')
if mode=='proof':
 from check_proofs import check_declared_proof_v2
 guarded(project/'lakefile.toml').write_text('name = "core038_operations"\nversion = "0.0.0"\n')
 roots=json.loads(read(guarded(F/'inputs/operation-typing-roots.json')))
 result=check_declared_proof_v2(project=project,compiled=compiled,sdk=sdk,backend=project,env=env,modules=plan['model_modules'],roots=roots,expected_files={row['module']:row['sha256']for row in rows},out=guarded(work/'check'),kernel_mode='selected-root-literal-replay-v2')
 assert case in ['baseline','benign'];print(json.dumps({'status':result['status'],'roots':len(roots),'native_correspondence':'unestablished'}));raise SystemExit(0)
for row in rows:
 module=row['module'];relative=module.replace('.','/')+'.lean';out=guarded(compiled/(module.replace('.','/')+'.olean'));out.parent.mkdir(parents=True,exist_ok=True)
 argv=[str(sdk/'bin/lean'),'-j1','-s131072','-M4096','-R',str(project),'-o',str(out),str(project/relative)]
 child=subprocess.run(argv,env=env,cwd=project,capture_output=True,timeout=300)
 for suffix,raw in [('.stdout.txt',child.stdout),('.stderr.txt',child.stderr)]:guarded(work/(module+suffix)).write_bytes(raw)
 guarded(work/(module+'.command.json')).write_text(json.dumps({'argv':argv,'exit_code':child.returncode})+'\n')
 if child.returncode:print(child.stdout.decode(errors='replace'));print(child.stderr.decode(errors='replace'));raise SystemExit(child.returncode)
assert case in ['baseline','benign'];print(json.dumps({'status':'independent_operation_typing_elaborated_only','modules':len(rows),'native_correspondence':'unestablished'}))
