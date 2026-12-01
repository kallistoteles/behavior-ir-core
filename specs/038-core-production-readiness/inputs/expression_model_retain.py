"""Retain concrete expression evidence, all failed attempts and resource-control provenance."""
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
cases=[('red001','missing',1,None),('green001','baseline',1,None),('green002','baseline2',1,None),('green003',None,None,'SpawnError'),('green004','baseline4',1,None),('green005','baseline5',1,None),('green006','baseline6',1,None),('green007','baseline7',1,None),('green008','baseline8',0,None)]
cases += [('laws001','laws',1,None),('laws002','laws2',1,None),('laws003','laws3',1,None),('laws004','laws4',0,None)]
cases += [('proof001','proof',1,None),('proof002','proof2',-9,'CacheGrowthLimit'),('proof003','proof3',0,None)]
cases += [(case+'001',case,1,None) for case in ['and-wrong','derived-capture','legacy-phase','stale-state','skip-candidate']]
cases += [('benign001','benign',0,None),('wrong-root001','wrong-root',1,None),('axiom-root001','axiom-root',1,None)]
assert len(cases)==24
paths=[];closures=[]
def walk(base):
 for current,dirs,files in os.walk(guarded(base),followlinks=False):
  dirs[:]=[n for n in dirs if n not in ['compiled','parameters.bin','compression_prover_key.bin']]
  for name in sorted(files):
   if name in ['parameters.bin','compression_prover_key.bin']:continue
   path=guarded(Path(current)/name);assert stat.S_ISREG(path.lstat().st_mode) and path.stat().st_size<=32*1024**2
   yield path
def close(run,code,stop=None):
 rr=read(guarded(E/run/'receipt.json'));aa=read(guarded(E/(run+'-source-after.json')));d,a=json.loads(rr),json.loads(aa)
 if stop is None:require_closed(d,a,{code})
 else:
  assert d['exit_code']==code and d['stop_reason']==stop and d['tree_empty'] and d['group_empty'] and not d['leftovers_killed'] and a['source_unchanged']
 assert all(a['manifest'][k]==quality['files_manifest'][k] for k in ['path','bytes','sha256'])
 return {'run':run,'exit_code':code,'stop_reason':stop,'leftovers_killed':d['leftovers_killed'],'wall_ns':d['wall_ns'],'receipt_sha256':sha(rr),'source_after_sha256':sha(aa),'native_source_manifest':a['manifest']}
for suffix,case,code,stop in cases:
 run='expression-model-'+suffix;closures.append(close(run,code,stop))
 if case is None:continue
 work=guarded(P/'expression-model-checks'/case);subject=load(work/'subject.json')
 assert subject['controller_sha256']==sha(read(guarded(work/'controller.py')))
 assert subject['plan_sha256']==sha(read(guarded(work/'plan.json')))
 for row in subject['sources']:
  raw=read(guarded(work/'project'/(row['module'].replace('.','/')+'.lean')))
  assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
 paths.extend(walk(work))
for run,code in [('allocation-phase22-red',1),('allocation-phase22-green',0),('expression-model-cleanup126',0)]:closures.append(close(run,code))
for case in ['proof3','benign']:
 work=guarded(P/'expression-model-checks'/case);d=load(work/'check/result.json');subject=load(work/'subject.json')
 assert d['status']=='proved_for_declared_subject' and len(d['audit'])==47
 assert d['kernel_scope']=='selected_expected_root_transitive_dependencies' and not d['feature_complete'] and d['feature_native_status']=='unestablished'
 assert d['literal_replay_control']['rejection_exit_code']==1 and b'fresh default kernel accepts' in read(guarded(work/'check/fresh-kernel/stdout.txt'))
 assert read(guarded(work/'roots.json'))==read(guarded(F/'inputs/expression-model-roots.json'))
 assert read(guarded(work/'controller.py'))==read(guarded(F/'inputs/expression_model_gate.py'))
 for row in subject['sources']:
  raw=read(guarded(work/'project'/(row['module'].replace('.','/')+'.lean')));current=read(guarded(F/'model'/(row['module'].replace('.','/')+'.lean')))
  if case=='benign' and row['module']=='Core038.Expressions':current+=b'\n-- Benign changed expression source.\n'
  assert raw==current
for case,diagnostic in [('wrong-root',b'Wrong expected theorem type'),('axiom-root',b'Unexpected transitive axiom')]:
 assert diagnostic in read(guarded(P/'expression-model-checks'/case/'check/lean-Audit/stdout.txt'))
for case in ['and-wrong','derived-capture','legacy-phase','stale-state','skip-candidate']:
 raw=read(guarded(E/('expression-model-'+case+'001')/'stdout.txt'))
 assert b'.lean:' in raw and b'error:' in raw and (b'unsolved goals' in raw or b'is false' in raw)
 assert b'heartbeat' not in raw and b'ModelControlAnchor' not in raw
paths.extend(walk(E/'allocation-phase22-source-001'))
for name in ['run.py','allocation-phase22.json','allocation-phase22.md','test_allocation_phase22.py','expression-model-001.json','expression-model-roots.json','expression_model_gate.py','expression_model_retain.py','model_gate.py','semantic-model-tools.json','cleanup121.py','cleanup122.py','cleanup123.py','cleanup124.py','cleanup125.py','cleanup126.py','cleanup127.py']:paths.append(guarded(F/'inputs'/name))
for module in load(F/'inputs/expression-model-001.json')['model_modules']:paths.append(guarded(F/'model'/(module.replace('.','/')+'.lean')))
cleanup=[]
for n in [121,122,124,127]:
 for suffix in ['plan','manifest']:
  path='evidence/cleanup'+str(n)+'-'+suffix+'.json';paths.append(guarded(F/path));cleanup.append(ref(path))
for n,case in [(123,'proof'),(125,'proof2'),(123,'proof3'),(123,'benign'),(123,'wrong-root'),(123,'axiom-root')]:
 for suffix in ['plan','manifest']:
  path='evidence/cleanup'+str(n)+'-expression-'+case+'-'+suffix+'.json';paths.append(guarded(F/path));cleanup.append(ref(path))
for name in ['manifest.json','result.json']:paths.append(guarded(E/'cleanup126-rlibs'/name))
rlib=load(E/'cleanup126-rlibs/manifest.json');raw=read(guarded(E/'cleanup126-rlibs/inputs.tar.xz'))
assert (len(raw),sha(raw))==(rlib['archive_bytes'],rlib['archive_sha256'])
entries=[];payloads={}
for path in sorted(set(paths),key=str):
 size,h=digest(path);member=h+'.payload';payloads.setdefault(member,path)
 entries.append({'path':str(path),'root_id':'private' if path.is_relative_to(P) else 'repository','relative_path':str(path.relative_to(P if path.is_relative_to(P) else R)),'bytes':size,'sha256':h,'mode':stat.S_IMODE(path.stat().st_mode),'archive_member':member})
out=guarded(E/'expression-model-pilot-001');out.mkdir(mode=0o700,exist_ok=False);archive=guarded(out/'inputs.tar.xz');members=[]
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
manifest={'format':'core038.expression-model-retention.v1','entries':entries,'members':members,'archive_bytes':size,'archive_sha256':h,'closures':closures,'controller_sha256':sha(read(guarded(Path(__file__)))),'scope':'Full model/controller/configuration versions, proof exports, generated checker/audit source, commands and logs, including import, syntax/script, spawn and quota failures. Compiled project products remain private; immutable rlib backup is bound separately. Actual failure outcomes are preserved.'}
guarded(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
index={'format':'core038.concrete-expression-model-result.v1','source_git_parent':'e7624bb32381d3902e5d51ff41aa221e67ff1a89','plan':ref('inputs/expression-model-001.json'),'expected_roots':ref('inputs/expression-model-roots.json'),'retention':ref('evidence/expression-model-pilot-001/manifest.json'),'native_quality':ref('evidence/current-native-quality-015.json'),'native_source_retention':ref('evidence/boundary-coverage-sources-001/index.json'),'checks':closures,'retention_run':'expression-model-retain001','universal_expected_roots':6,'closed_expected_roots':41,'positive_fresh_kernel_checks':2,'semantic_controls':['and-wrong','derived-capture','legacy-phase','stale-state','skip-candidate'],'audit_controls':['wrong-root','axiom-root'],'allocation':ref('inputs/allocation-phase22.json'),'allocation_controls':6,'allocation_frame':ref('evidence/allocation-phase22-source-001/frame.json'),'cleanup':cleanup,'rlib_archive_manifest':ref('evidence/cleanup126-rlibs/manifest.json'),'rlib_reclamation':ref('evidence/cleanup126-rlibs/result.json'),'failed_attempts':{'green003':'SpawnError from mistyped interpreter; no child model execution.','proof001':'Missing transitive audit import; not a rejected theorem.','proof002':'CacheGrowthLimit after type/axiom audit; no fresh-kernel pass and no killed leftovers. Complete matching checker subsequently shares storage without changing failure status.','other_early_attempts':'Preserved module/API, namespace, dependent-type/termination, fixture syntax/reduction and proof-script/linter failures remain separate from valid checks.'},'scope':'Concrete independent all24-expression/3-query/6-fold evaluator candidate over erased runtime values and annotated finite resolved bodies. Six general laws and41 closed expected claims are independently checked. No fuel result or native runtime change. Complete typing/admission, native resolution/expansion, canonical containers/keys, acquisition/fact errors, original displays/errors/observations, full actions/reads/migrations, P1-P8/Safety, performance/lifecycle and independent release remain open.','native_correspondence':'unestablished','task_T007_complete':False,'completed_tasks':15,'total_tasks':37,'whole_product_complete':False}
path=guarded(E/'expression-model-001.json');assert not path.exists();path.write_text(json.dumps(index,indent=2)+'\n')
print(json.dumps({'closed_model_runs':24,'other_closed_runs':3,'files':len(entries),'unique_payloads':len(members),'archive_bytes':size,'universal_roots':6,'closed_roots':41,'task_T007_complete':False}))
