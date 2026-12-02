"""Retain complete typing inputs, exact failures and independent proof/control evidence."""
import hashlib,json,os,re,stat,sys,tarfile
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
own_run=sys.argv[1] if len(sys.argv)>1 else 'operation-typing-retain001'
assert re.fullmatch('operation-typing-retain[0-9]+',own_run)
stage=guarded(P/'operation-typing-retention'/own_run);stage.mkdir(mode=0o700,parents=True,exist_ok=False);guarded(stage/'controller.py').write_bytes(read(guarded(Path(__file__))))
quality=load(E/'current-native-quality-015.json');verify(R,E,quality['files_manifest'])
current_roots=load(F/'inputs/operation-typing-roots.json');assert len(current_roots)==102
def walk(base):
 for current,dirs,files in os.walk(guarded(base),followlinks=False):
  dirs[:]=sorted(n for n in dirs if n not in ['compiled','parameters.bin','compression_prover_key.bin'])
  for name in sorted(files):
   if name in ['parameters.bin','compression_prover_key.bin']:continue
   path=guarded(Path(current)/name);assert stat.S_ISREG(path.lstat().st_mode) and path.stat().st_size<=32*1024**2
   yield path
paths=[guarded(stage/'controller.py')];closures=[];subjects=[]
for entry in sorted(guarded(E).iterdir()):
 name=entry.name
 if not re.fullmatch(r'(?:operation-typing-|normalized-typing-|allocation-phase23-)[A-Za-z0-9-]+',name) or name==own_run:continue
 entry=guarded(entry)
 if not stat.S_ISDIR(entry.lstat().st_mode):continue
 rp=guarded(entry/'receipt.json');ap=guarded(E/(name+'-source-after.json'))
 if not rp.exists():continue
 rr=read(rp);aa=read(ap);r,a=json.loads(rr),json.loads(aa)
 if r['stop_reason'] is None:require_closed(r,a,{0,1})
 else:assert r['stop_reason'] in ['CacheGrowthLimit','ArtifactGrowthLimit','SpawnError'] and r['exit_code'] in [-9,None] and r['tree_empty'] and r['group_empty'] and r['leftovers_killed'] is False and a['source_unchanged']
 assert all(a['manifest'][k]==quality['files_manifest'][k] for k in ['path','bytes','sha256'])
 closures.append({'run':name,'exit_code':r['exit_code'],'stop_reason':r['stop_reason'],'wall_ns':r['wall_ns'],'leftovers_killed':r['leftovers_killed'],'receipt_sha256':sha(rr),'source_after_sha256':sha(aa),'native_source_manifest':a['manifest']})
 paths.extend(walk(entry));paths.append(ap)
 argv=r['argv']
 if any(Path(arg).name=='operation_typing_retain.py' for arg in argv):
  prior_controller=guarded(P/'operation-typing-retention'/name/'controller.py')
  if prior_controller.exists():paths.append(prior_controller)
  else:assert r['stop_reason']=='SpawnError' and r['exit_code'] is None
 for index,arg in enumerate(argv):
  if Path(arg).name!='operation_typing_gate.py':continue
  case=argv[index+1];assert re.fullmatch('[A-Za-z0-9-]+',case)
  work=guarded(P/'operation-typing-checks'/case);subject=load(work/'subject.json')
  assert subject['controller_sha256']==sha(read(guarded(work/'controller.py'))) and subject['plan_sha256']==sha(read(guarded(work/'plan.json')))
  for row in subject['sources']:
   raw=read(guarded(work/'project'/(row['module'].replace('.','/')+'.lean')));assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
  subjects.append({'run':name,'work':case,'case':subject['case'],'mode':subject['mode'],'sources':subject['sources'],'controller_sha256':subject['controller_sha256'],'plan_sha256':subject['plan_sha256']})
  paths.extend(walk(work))
byrun={r['run']:r for r in closures};assert len(byrun)==len(closures)
positive=[]
for case,run,count in [('proof6','operation-typing-proof006',98),('proof8','operation-typing-proof008',102),('proof9','operation-typing-proof009',102),('benign2','operation-typing-benign002',102)]:
 assert byrun[run]['exit_code']==0 and byrun[run]['stop_reason'] is None
 work=guarded(P/'operation-typing-checks'/case);d=load(work/'check/result.json');roots=load(work/'roots.json')
 assert d['status']=='proved_for_declared_subject' and len(d['audit'])==count and roots==current_roots[:count]
 assert d['kernel_scope']=='selected_expected_root_transitive_dependencies' and not d['feature_complete'] and d['feature_native_status']=='unestablished'
 assert d['literal_replay_control']['rejection_exit_code']==1 and b'fresh default kernel accepts' in read(guarded(work/'check/fresh-kernel/stdout.txt'))
 if count==102:
  for row in load(work/'subject.json')['sources']:
   raw=read(guarded(work/'project'/(row['module'].replace('.','/')+'.lean')));expected=read(guarded(F/'model'/(row['module'].replace('.','/')+'.lean')))
   if case=='benign2' and row['module']=='Core038.OperationTyping':expected+=b'\n-- Benign changed operation typing source.\n'
   assert raw==expected
 positive.append({'run':run,'work':case,'root_count':count,'result_sha256':sha(read(guarded(work/'check/result.json'))),'literal_invalid_proof_rejected':True})
effective={'singleton-bool':('001',['OperationTypingChecks.lean','Tactic `decide` proved','is false']),'ignore-permission':('002',['OperationTypingChecks.lean','Tactic `decide` proved','is false']),'unit-hash-only':('001',['OperationTypingChecks.lean','Tactic `decide` proved','is false']),'erase-exact-unit':('001',['OperationTyping.lean','Tactic `rfl` failed']),'wrong-argument-type':('001',['NormalizedTyping.lean','Type mismatch']),'truncate-arguments':('001',['NormalizedTyping.lean','unsolved goals']),'forge-annotation':('001',['NormalizedTyping.lean','unsolved goals']),'migration-bypass':('001',['NormalizedTyping.lean','unsolved goals']),'untyped-members':('001',['NormalizedTyping.lean','unsolved goals']),'mixed-query':('001',['NormalizedTyping.lean','Invalid field','True.symm'])}
semantic=[]
for case,(suffix,diagnostics) in effective.items():
 run='operation-typing-'+case+suffix;r=byrun[run];raw=read(guarded(E/run/'stdout.txt'));err=read(guarded(E/run/'stderr.txt'))
 assert r['exit_code']==1 and r['stop_reason'] is None and all(d.encode() in raw for d in diagnostics)
 assert b'heartbeat' not in raw and b'Variable name' not in raw and b'AssertionError' not in err and b'ModelControlAnchor' not in err
 semantic.append({'case':case,'run':run,'diagnostics':diagnostics,'forced_final_assertion':False})
assert b'Variable name `n`' in read(guarded(E/'operation-typing-ignore-permission001/stdout.txt'))
for case,diagnostic in [('wrong-root','Wrong expected theorem type'),('axiom-root','Unexpected transitive axiom')]:
 run='operation-typing-'+case+'001';assert byrun[run]['exit_code']==1 and byrun[run]['stop_reason'] is None
 assert diagnostic.encode() in read(guarded(P/'operation-typing-checks'/case/'check/lean-Audit/stdout.txt'))
for case,run,code in [('survivor-red','operation-typing-survivor-red001',1),('survivor-green','operation-typing-survivor-green001',0)]:
 assert byrun[run]['exit_code']==code and byrun[run]['stop_reason'] is None
 work=guarded(P/'operation-typing-checks'/case)
 for module in load(work/'plan.json')['model_modules']:assert load(work/(module+'.command.json'))['exit_code']==0
 assert (b'AssertionError' in read(guarded(E/run/'stderr.txt')))==(code==1)
paths.append(guarded(E/'typing-044-partial-retention-move.json'))
for source in ['allocation-phase23-source-001','typing-044-controller-source-001']:paths.extend(walk(E/source))
for entry in sorted(guarded(E).iterdir()):
 if re.fullmatch(r'cleanup(?:128|129|130|131|132|133|134|135)-.*\.json',entry.name):paths.append(guarded(entry))
for name in ['run.py','allocation.json','allocation-phase23.md','test_allocation_phase23.py','operation-typing-001.json','operation-typing-roots.json','operation_typing_gate.py','operation_typing_retain.py','model_gate.py','semantic-model-tools.json','profile-production-evidence160.json']+[f'allocation-phase{n}.json'for n in range(2,24)]+[f'cleanup{n}.py'for n in range(128,136) if n!=134]+['cleanup134.py']:
 path=guarded(F/'inputs'/name)
 if path.exists():paths.append(path)
for module in load(F/'inputs/operation-typing-001.json')['model_modules']:paths.append(guarded(F/'model'/(module.replace('.','/')+'.lean')))
paths.extend([guarded(E/'current-native-quality-015.json'),guarded(E/quality['files_manifest']['path']),guarded(E/'boundary-coverage-sources-001/index.json')])
entries=[];payloads={}
for path in sorted(set(paths),key=str):
 size,h=digest(path);member=h+'.payload';payloads.setdefault(member,path)
 entries.append({'path':str(path),'root_id':'private'if path.is_relative_to(P)else'repository','relative_path':str(path.relative_to(P if path.is_relative_to(P)else R)),'bytes':size,'sha256':h,'mode':stat.S_IMODE(path.stat().st_mode),'archive_member':member})
out=guarded(E/'operation-typing-pilot-001');out.mkdir(mode=0o700,exist_ok=False);archive=guarded(out/'inputs.tar.xz');members=[]
replay_order={}
for subject in subjects:
 work=guarded(P/'operation-typing-checks'/subject['work'])
 if subject['mode']!='proof':continue
 root_digest=sha(read(guarded(work/'roots.json')))
 for order,suffix in enumerate(['check/export-roots/stdout.txt','check/wrong-root-proof.jsonl']):
  path=guarded(work/suffix)
  if path.exists():replay_order.setdefault(sha(read(path))+'.payload',(root_digest,order))
ordered=sorted(payloads.items(),key=lambda item:(0,*replay_order[item[0]],item[0]) if item[0] in replay_order else (1,'',0,item[0]))
with tarfile.open(archive,'w:xz',preset=8) as tar:
 for name,path in ordered:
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
manifest={'format':'core038.operation-typing-retention.v1','entries':entries,'members':members,'archive_bytes':size,'archive_sha256':h,'closures':closures,'subjects':subjects,'controller_sha256':sha(read(guarded(Path(__file__)))),'compression':{'format':'standard tar/xz','preset':8,'dictionary_bytes':33554432,'ordering':'Complete proof/invalid-proof exports clustered by exact expected-root catalog, then other payloads.'},'failed_partial_compressed_output':ref('evidence/typing-044-partial-retention-move.json'),'scope':'Every executed model/controller/configuration version, commands, logs, full proof exports and checker/audit source, including quota, linter, setup and forced-survivor failures. Compiled products remain private; historical cache cleanup is bound by ledgers to unchanged complete published archives. No failed run is promoted.'}
guarded(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
index={'format':'core038.operation-normalized-typing-result.v1','source_git_parent':'6ba47a8457a7f595712a302c0f1659de90a86c15','plan':ref('inputs/operation-typing-001.json'),'expected_roots':ref('inputs/operation-typing-roots.json'),'retention':ref('evidence/operation-typing-pilot-001/manifest.json'),'native_quality':ref('evidence/current-native-quality-015.json'),'checks':closures,'positive_checks':positive,'universal_roots':13,'closed_roots':89,'effective_semantic_controls':semantic,'audit_controls':['wrong-root','axiom-root'],'excluded_semantic_control':{'run':'operation-typing-ignore-permission001','reason':'Unused-variable linting, not a semantic rejection; corrected002 is the effective control.'},'survivor_canary':{'red':'operation-typing-survivor-red001','green':'operation-typing-survivor-green001','all_model_modules_elaborate_both':True,'current_surviving_mutant_returns_success':True},'allocation':ref('inputs/allocation-phase23.json'),'allocation_controls':6,'allocation_frame':ref('evidence/allocation-phase23-source-001/frame.json'),'retention_run':own_run,'native_source_changed':False,'native_correspondence':'unestablished','evaluation_type_safety':'unestablished','whole_product_complete':False,'completed_tasks':15,'total_tasks':37,'scope':'Independent complete operation dispatch and declarative normalized typing over24 expression/3 query forms, ordered conversion images, exact arguments/declarations, scope/locality, enum/fold and migration requirements. This is no native admission/P1/P2 or full transition/error/observation proof; every production requirement remains unchanged.'}
guarded(E/'operation-typing-001.json').write_text(json.dumps(index,indent=2)+'\n');verify(R,E,quality['files_manifest'])
print(json.dumps({'files':len(entries),'unique_payloads':len(members),'archive_bytes':size,'supervised_precursors':len(closures),'model_subjects':len(subjects),'universal_roots':13,'closed_roots':89,'effective_semantic_controls':len(semantic),'whole_product_complete':False}))
