"""Retain complete closed relational source/proof products and their exact outcomes."""
import hashlib,json,os,stat,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from endpoint_retain import digest
from phase_profile_logic import require_closed
from source_manifest import verify
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def load(path):return json.loads(read(guarded(path)))
def ref(path):
 raw=read(guarded(F/path));return {'path':path,'bytes':len(raw),'sha256':sha(raw)}
quality=load(E/'current-native-quality-015.json');verify(R,E,quality['files_manifest'])
previous=load(E/'boundary-coverage-sources-001/index.json')
assert any(all(row['source_manifest'][k]==quality['files_manifest'][k] for k in ['path','bytes','sha256']) for row in previous['runs'])
cases=[('red001','missing',1),('green001','baseline',1),('green002','baseline2',1),('green003','baseline3',1),('green004','baseline4',1),('green005','baseline5',0),('proof001','proof',0)]
cases += [(case+'001',case,1) for case in ['skip-right','eager-fold','late-overflow','forget-seen','reverse-extreme']]
cases += [('benign001','benign',0),('wrong-root001','wrong-root',1),('axiom-root001','axiom-root',1)]
assert len(cases)==15
paths=[];closures=[]
def walk(base):
 for current,dirs,files in os.walk(guarded(base),followlinks=False):
  dirs[:]=[n for n in dirs if n not in ['compiled','parameters.bin','compression_prover_key.bin']]
  for name in sorted(files):
   if name in ['parameters.bin','compression_prover_key.bin']:continue
   path=guarded(Path(current)/name);assert stat.S_ISREG(path.lstat().st_mode) and path.stat().st_size<=32*1024**2
   yield path
for suffix,case,code in cases:
 run='relational-model-'+suffix;rr=read(guarded(E/run/'receipt.json'));aa=read(guarded(E/(run+'-source-after.json')));receipt,after=json.loads(rr),json.loads(aa)
 require_closed(receipt,after,{code})
 assert all(after['manifest'][k]==quality['files_manifest'][k] for k in ['path','bytes','sha256'])
 work=guarded(P/'relational-model-checks'/case);subject=load(work/'subject.json')
 assert subject['controller_sha256']==sha(read(guarded(work/'controller.py')))
 assert subject['plan_sha256']==sha(read(guarded(work/'plan.json')))
 for row in subject['sources']:
  raw=read(guarded(work/'project'/(row['module'].replace('.','/')+'.lean')))
  assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
 closures.append({'run':run,'case':case,'exit_code':code,'stop_reason':None,'wall_ns':receipt['wall_ns'],'receipt_sha256':sha(rr),'source_after_sha256':sha(aa),'native_source_manifest':after['manifest']})
 paths.extend(walk(work))
for case in ['proof','benign']:
 work=guarded(P/'relational-model-checks'/case);result=load(work/'check/result.json');subject=load(work/'subject.json')
 assert result['status']=='proved_for_declared_subject' and len(result['audit'])==14
 assert result['kernel_scope']=='selected_expected_root_transitive_dependencies' and not result['feature_complete'] and result['feature_native_status']=='unestablished'
 assert result['literal_replay_control']['rejection_exit_code']==1
 assert b'fresh default kernel accepts' in read(guarded(work/'check/fresh-kernel/stdout.txt'))
 assert read(guarded(work/'roots.json'))==read(guarded(F/'inputs/relational-model-roots.json'))
 assert read(guarded(work/'controller.py'))==read(guarded(F/'inputs/relational_model_gate.py'))
 for row in subject['sources']:
  raw=read(guarded(work/'project'/(row['module'].replace('.','/')+'.lean')))
  current=read(guarded(F/'model'/(row['module'].replace('.','/')+'.lean')))
  if case=='benign' and row['module']=='Core038.Relational':current+=b'\n-- Benign changed relational model source.\n'
  assert raw==current
for case,diagnostic in [('wrong-root',b'Wrong expected theorem type'),('axiom-root',b'Unexpected transitive axiom')]:
 assert diagnostic in read(guarded(P/'relational-model-checks'/case/'check/lean-Audit/stdout.txt'))
for case,diagnostic in [('skip-right',b'error: unsolved goals'),('eager-fold',b'error: unsolved goals'),('late-overflow',b'error: unsolved goals'),('forget-seen',b'grind'),('reverse-extreme',b'is false')]:
 raw=read(guarded(E/('relational-model-'+case+'001')/'stdout.txt'));assert diagnostic in raw and b'error:' in raw
 assert b'heartbeat' not in raw and b'ModelControlAnchor' not in raw
for name in ['relational_model_gate.py','relational_model_retain.py','relational-model-001.json','relational-model-roots.json','cleanup120.py','semantic-model-tools.json']:paths.append(guarded(F/'inputs'/name))
for module in ['Numeric','Sequencing','Relational','RelationalChecks']:paths.append(guarded(F/'model/Core038'/(module+'.lean')))
cleanup=[]
for case in ['axiom-root2','proof','benign','wrong-root','axiom-root']:
 for suffix in ['plan','manifest']:
  path='evidence/cleanup120-'+case+'-'+suffix+'.json';paths.append(guarded(F/path));cleanup.append(ref(path))
entries=[];payloads={}
for path in sorted(set(paths),key=str):
 size,h=digest(path);member=h+'.payload';payloads.setdefault(member,path)
 entries.append({'path':str(path),'root_id':'private' if path.is_relative_to(P) else 'repository','relative_path':str(path.relative_to(P if path.is_relative_to(P) else R)),'bytes':size,'sha256':h,'mode':stat.S_IMODE(path.stat().st_mode),'archive_member':member})
out=guarded(E/'relational-model-pilot-001');out.mkdir(mode=0o700,exist_ok=False);archive=guarded(out/'inputs.tar.xz');members=[]
with tarfile.open(archive,'w:xz') as tar:
 for name,path in sorted(payloads.items()):
  size,h=digest(path);info=tarfile.TarInfo(name);info.size=size;info.mode=0o600;info.mtime=0
  with guarded(path).open('rb') as stream:tar.addfile(info,stream)
  members.append({'name':name,'bytes':size,'sha256':h})
with tarfile.open(archive,'r:xz') as tar:
 assert tar.getnames()==[row['name']for row in members]
 for row in members:
  with tar.extractfile(row['name']) as stream:raw=stream.read(32*1024**2+1)
  assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
for row in entries:
 path=guarded(Path(row['path']));assert digest(path)==(row['bytes'],row['sha256']) and stat.S_IMODE(path.stat().st_mode)==row['mode']
size,h=digest(archive)
manifest={'format':'core038.relational-model-retention.v1','entries':entries,'members':members,'archive_bytes':size,'archive_sha256':h,'closures':closures,'controller_sha256':sha(read(guarded(Path(__file__)))),'scope':'Full source versions, self-bound executed controllers, proof exports, audit/checker source, commands and logs. Compiled products remain private; their commands/hashes are retained. Identical closed checker binaries share storage. No native P1-P8 or whole-model closure.'}
guarded(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
reclaimed=sum(load(E/('cleanup120-'+case+'-manifest.json'))['allocated_bytes_reclaimed'] for case in ['axiom-root2','proof','benign','wrong-root','axiom-root'])
index={'format':'core038.independent-relational-model-result.v1','source_git_parent':'a19108f5760ed85a6b7902023d6a9c80850b23cc','plan':ref('inputs/relational-model-001.json'),'expected_roots':ref('inputs/relational-model-roots.json'),'retention':ref('evidence/relational-model-pilot-001/manifest.json'),'native_quality':ref('evidence/current-native-quality-015.json'),'native_source_retention':ref('evidence/boundary-coverage-sources-001/index.json'),'checks':closures,'retention_run':'relational-model-retain001','universal_expected_roots':14,'closed_elaboration_examples':34,'positive_fresh_kernel_checks':2,'semantic_controls':['skip-right','eager-fold','late-overflow','forget-seen','reverse-extreme'],'audit_controls':['wrong-root','axiom-root'],'cleanup':cleanup,'allocated_bytes_reclaimed':reclaimed,'failed_attempts':{'red001':'Missing module before implementation.','green001':'Reserved name and proof-script ambiguity.','green002':'Three induction/rewrite script failures.','green003':'Fixture type inference/default reduction limits; model laws elaborate.','green004':'Three decimal fixture reductions need explicit rational operation exposure.'},'scope':'Complete combinator definitions for three query forms and six folds, with 14 specific universal laws and 34 closed regressions. Body meanings, candidate ordering, uniqueness keys, numeric payload interpretations and error lifting are explicit inputs, not assumed native equivalence. General min/max optimality, complete expression/capture/phase semantics, admission, native key/error/observation encoding, P1-P8 and production/performance/release remain open.','native_correspondence':'unestablished','task_T007_complete':False,'completed_tasks':15,'total_tasks':37,'whole_product_complete':False}
index_path=guarded(E/'relational-model-001.json');assert not index_path.exists();index_path.write_text(json.dumps(index,indent=2)+'\n')
print(json.dumps({'closed_model_runs':len(closures),'files':len(entries),'unique_payloads':len(members),'archive_bytes':size,'expected_roots':14,'closed_examples':34,'allocated_bytes_reclaimed':reclaimed,'task_T007_complete':False}))
