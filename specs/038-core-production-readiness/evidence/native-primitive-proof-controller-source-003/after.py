"""Check unchanged actual-production generated bodies and independent leaf claims."""
import hashlib,json,os,re,stat,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
from model_gate import tools
from nonpos_lean_probe_v2 import dependency_library_paths
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def load(p):return json.loads(read(guarded(p)))
name,mode=sys.argv[1:3];assert re.fullmatch('[a-z0-9-]+',name)and mode in ['smoke','model','proof','audit']
assert len(sys.argv) in [3,5]
if len(sys.argv)==5:
 assert sys.argv[3]=='--plan'
 plan_path=guarded(Path(sys.argv[4]));plan_path.resolve().relative_to(F/'inputs')
else:plan_path=guarded(F/'inputs/native-primitive-proof-plan-001.json')
plan=load(plan_path)
producer=guarded(P/'typing-extractions'/plan['producer_work']);run=plan['producer_run']
require_closed(load(E/run/'receipt.json'),load(E/(run+'-source-after.json')),{0})
subject=load(producer/'subject.json');outcome=load(producer/'result.json');closure=load(producer/'body-closure.json')
assert subject['source_mode']=='production'and subject['source_root']==str(R)and subject['projection']is None
assert outcome['charon_succeeded']is True and outcome['aeneas_succeeded']is True and closure['complete']is True
assert len(closure['methods'])==2 and all(row['complete_actual_body']is True and row['matching_local_functions']==1 for row in closure['methods'])
assert sha(read(producer/'behavior_core.llbc'))==closure['llbc_sha256']
owner=subject['config']['owner'];assert sha(read(guarded(R/owner['path'])))==owner['sha256']==sha(read(producer/'types.rs'))==closure['owner_sha256']
config=tools();native=load(F/'inputs/tools.json');backend=guarded(Path(native['backend']));library=guarded(backend/'.lake/build/lib/lean')
canonical=guarded(P/'typing-proofs/shape002/imports')
cr=load(E/'typing-shape-proof002/receipt.json');ca=load(E/'typing-shape-proof002-source-after.json');assert cr['tree_empty']is True and cr['group_empty']is True and ca['source_unchanged']is True
work=guarded(P/'native-primitive-proofs'/name);work.mkdir(mode=0o700,parents=True,exist_ok=False)
for path,target in [(Path(__file__),'controller.py'),(plan_path,'plan.json')]:guarded(work/target).write_bytes(read(guarded(path)))
project=guarded(work/'project');compiled=guarded(work/'compiled');imports=guarded(work/'imports')
for path in [project,compiled,imports]:path.mkdir()
entries=[]
def import_library(base):
 for filename in sorted(os.listdir(guarded(base))):
  if filename in ['parameters.bin','compression_prover_key.bin']:continue
  source=guarded(base/filename);st=source.lstat()
  if stat.S_ISDIR(st.st_mode):import_library(source);continue
  assert stat.S_ISREG(st.st_mode)
  relative=str(source.relative_to(library));raw=read(source);retained=guarded(canonical/relative);rs=retained.lstat()
  assert stat.S_ISREG(rs.st_mode)and rs.st_uid==os.getuid()and stat.S_IMODE(rs.st_mode)in [0o600,0o644]and read(retained)==raw
  assert (rs.st_dev,rs.st_ino)!=(st.st_dev,st.st_ino)
  target=guarded(imports/relative);target.parent.mkdir(parents=True,exist_ok=True);os.link(retained,target)
  entries.append({'path':relative,'bytes':len(raw),'sha256':sha(raw)})
  assert len(entries)<=4096 and sum(row['bytes']for row in entries)<=256*1024**2
import_library(library)
sources=[];modules=[]
for module,relative in [('BehaviorCore.Types','Types.lean'),('BehaviorCore.Funs','Funs.lean')]:
 raw=read(guarded(producer/'generated'/relative));target=guarded(project/(module.replace('.','/')+'.lean'));target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
 sources.append({'module':module,'bytes':len(raw),'sha256':sha(raw),'original':str(producer/'generated'/relative)});modules.append(module)
if mode!='smoke':
 for module in plan['model_modules']:
  override=plan.get('model_overrides',{}).get(module)
  if override is not None:
   assert module=='Core038.NativePrimitives'
   model_source=guarded(F/override);model_source.resolve().relative_to(F/'inputs')
  else:model_source=guarded(F/'model'/(module.replace('.','/')+'.lean'))
  raw=read(model_source);target=guarded(project/(module.replace('.','/')+'.lean'));target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
  sources.append({'module':module,'bytes':len(raw),'sha256':sha(raw)});modules.append(module)
if mode=='audit':
 from check_proofs import theorem_audit_source_v2
 roots_path=guarded(F/'inputs/native-primitive-roots.json');roots=load(roots_path)
 guarded(work/'roots.json').write_bytes(read(roots_path))
 raw=theorem_audit_source_v2(modules[-1],roots).encode()
 guarded(project/'Audit.lean').write_bytes(raw)
 sources.append({'module':'Audit','bytes':len(raw),'sha256':sha(raw),'generator':'unchanged check_proofs.theorem_audit_source_v2'});modules.append('Audit')
imported={'format':'core036.declared-import-context.v2','root':str(imports),'entries':entries}
env=dict(os.environ);env.update(config['environment']);env.update(LEAN_PATH=os.pathsep.join(map(str,[compiled,imports,*dependency_library_paths(backend)])),LEAN_NUM_THREADS='1',MALLOC_ARENA_MAX='2',TMPDIR=str(P/'tmp'));env.pop('LD_PRELOAD',None)
guarded(work/'subject.json').write_text(json.dumps({'format':'core038.actual-primitive-proof-subject.v1','mode':mode,'producer_work':plan['producer_work'],'producer_run':run,'producer_subject_sha256':sha(read(producer/'subject.json')),'producer_closure_sha256':sha(read(producer/'body-closure.json')),'sources':sources,'application_imports':imported,'source_owner':owner,'native_correspondence':'unestablished','whole_product_complete':False},indent=2)+'\n')
if mode=='proof':
 from check_proofs import check_declared_proof_v2
 roots_path=guarded(F/'inputs/native-primitive-roots.json');roots=load(roots_path);guarded(work/'roots.json').write_bytes(read(roots_path));guarded(project/'lakefile.toml').write_text('name = "core038_native_primitives"\nversion = "0.0.0"\n')
 result=check_declared_proof_v2(project=project,compiled=compiled,sdk=Path(config['sdk']),backend=backend,env=env,modules=modules,roots=roots,expected_files={row['module']:row['sha256']for row in sources},out=guarded(work/'check'),kernel_mode='selected-root-literal-replay-v2',imported_context=imported)
 print(json.dumps({'status':result['status'],'roots':len(roots),'whole_product_complete':False}));raise SystemExit(0)
for row in sources:
 module=row['module'];output=guarded(compiled/(module.replace('.','/')+'.olean'));output.parent.mkdir(parents=True,exist_ok=True)
 argv=[str(Path(config['sdk'])/'bin/lean'),'-j1','-s131072','-M4096','-R',str(project),'-o',str(output),str(project/(module.replace('.','/')+'.lean'))]
 child=subprocess.run(argv,cwd=project,env=env,capture_output=True,timeout=120)
 for suffix,raw in [('stdout.txt',child.stdout),('stderr.txt',child.stderr)]:guarded(work/(module+'.'+suffix)).write_bytes(raw)
 guarded(work/(module+'.command.json')).write_text(json.dumps({'argv':argv,'exit_code':child.returncode})+'\n')
 if child.returncode:print(child.stdout.decode(errors='replace'));print(child.stderr.decode(errors='replace'));raise SystemExit(child.returncode)
print(json.dumps({'status':'actual_generated_primitive_modules_elaborated_only','modules':len(modules),'whole_product_complete':False}))
