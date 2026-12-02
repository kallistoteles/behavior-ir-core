"""Retain complete closed migration subjects and independently checked evidence."""
import hashlib,json,os,re,stat,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
from source_manifest import verify
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def load(path):return json.loads(read(guarded(path)))
def ref(relative):
 raw=read(guarded(F/relative));return {'path':relative,'bytes':len(raw),'sha256':sha(raw)}
own_run=sys.argv[1];assert re.fullmatch('migration-model-retain[0-9]+',own_run)
stage=guarded(P/'migration-model-retention'/own_run);stage.mkdir(mode=0o700,parents=True,exist_ok=False)
guarded(stage/'controller.py').write_bytes(read(guarded(Path(__file__))))
quality=load(E/'current-native-quality-015.json');verify(R,E,quality['files_manifest'])
roots=load(F/'inputs/migration-model-roots.json');assert len(roots)==40
policy=load(F/'inputs/migration-retention-policy.json')
assert policy['ordinary_file_bytes']==32*1024**2 and policy['proof_transport_file_bytes']==32*1024**2 and policy['stream_block_bytes']==65536
registered={}
for row in policy['proof_transport_scope']:
 require_closed(load(E/row['successful_run']/'receipt.json'),load(E/(row['successful_run']+'-source-after.json')),{0})
 assert sha(read(guarded(Path(row['result_path']))))==row['result_sha256']
 registered[str(guarded(Path(row['path'])))]=row
assert len(registered)==4
def digest(path):
 path=guarded(path);st=path.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid()
 limit=policy['proof_transport_file_bytes']if str(path)in registered else policy['ordinary_file_bytes']
 assert st.st_size<=limit
 h=hashlib.sha256();size=0
 with path.open('rb') as stream:
  for block in iter(lambda:stream.read(65536),b''):
   size+=len(block);assert size<=limit;h.update(block)
 assert size==st.st_size
 if str(path)in registered:assert h.hexdigest()==registered[str(path)]['expected_sha256']
 return size,h.hexdigest(),limit
def walk(base):
 base=guarded(base)
 for name in sorted(os.listdir(base)):
  if name in ['compiled','parameters.bin','compression_prover_key.bin']:continue
  path=guarded(base/name);st=path.lstat()
  if stat.S_ISDIR(st.st_mode):yield from walk(path)
  else:assert stat.S_ISREG(st.st_mode);digest(path);yield path
paths=[guarded(stage/'controller.py')];closures=[];subjects=[]
for name in sorted(os.listdir(guarded(E))):
 if not re.fullmatch(r'(?:migration-model-|migration-native-|allocation-phase26-)[A-Za-z0-9-]+',name) or name==own_run:continue
 entry=guarded(E/name)
 if not stat.S_ISDIR(entry.lstat().st_mode):continue
 rp=guarded(entry/'receipt.json');ap=guarded(E/(name+'-source-after.json'))
 if not rp.exists():continue
 r,a=load(rp),load(ap)
 if r['stop_reason']is None:require_closed(r,a,{0,1})
 elif name in ['migration-model-wrong-root001','migration-model-axiom-root001','migration-model-axiom-root002']:
  killed=name=='migration-model-axiom-root001'
  assert r['exit_code']==-9 and r['stop_reason']=='CacheGrowthLimit' and r['leftovers_killed']is killed and r['tree_empty']is True and r['group_empty']is True and a['source_unchanged']is True
 else:raise ValueError('UnqualifiedMigrationClosure:'+name)
 assert all(a['manifest'][k]==quality['files_manifest'][k]for k in ['path','bytes','sha256'])
 closures.append({'run':name,'exit_code':r['exit_code'],'stop_reason':r['stop_reason'],'wall_ns':r['wall_ns'],'leftovers_killed':r['leftovers_killed'],'receipt_sha256':sha(read(rp)),'source_after_sha256':sha(read(ap))})
 paths.extend(walk(entry));paths.append(ap)
 for i,arg in enumerate(r['argv']):
  if Path(arg).name=='migration_model_gate.py':
   workname=r['argv'][i+1];assert re.fullmatch('[a-zA-Z0-9-]+',workname)
   work=guarded(P/'migration-model-checks'/workname)
   subject=load(work/'subject.json')
   assert subject['controller_sha256']==sha(read(guarded(work/'controller.py'))) and subject['plan_sha256']==sha(read(guarded(work/'plan.json')))
   for row in subject['sources']:
    raw=read(guarded(work/'project'/(row['module'].replace('.','/')+'.lean')));assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
   subjects.append({'run':name,'work':workname,**subject});paths.extend(walk(work))
  elif Path(arg).name=='migration_native_compare.py':
   workname=r['argv'][i+1];assert re.fullmatch('[a-zA-Z0-9-]+',workname)
   paths.extend(walk(P/'migration-native-comparison'/workname))
  elif Path(arg).name in ['migration_model_diagnose.py','migration_audit_diagnose.py']:
   workname=r['argv'][i+1];assert re.fullmatch('[a-zA-Z0-9-]+',workname)
   parent='migration-model-diagnosis'if Path(arg).name=='migration_model_diagnose.py'else'migration-audit-diagnosis'
   paths.extend(walk(P/parent/workname))
  elif Path(arg).name=='migration_model_retain.py':
   prior=guarded(P/'migration-model-retention'/name/'controller.py')
   if prior.exists():paths.append(prior)
byrun={r['run']:r for r in closures};assert len(byrun)==len(closures)
positive=[]
for workname,run in [('proof3','migration-model-proof003'),('benign1','migration-model-benign001')]:
 assert byrun[run]['exit_code']==0 and byrun[run]['stop_reason']is None
 work=guarded(P/'migration-model-checks'/workname);d=load(work/'check/result.json')
 assert d['status']=='proved_for_declared_subject' and len(d['audit'])==40 and d['export_policy']['declaration_count']==4489 and load(work/'roots.json')==roots
 assert d['kernel_scope']=='selected_expected_root_transitive_dependencies' and d['feature_complete']is False and d['feature_native_status']=='unestablished'
 assert d['literal_replay_control']['rejection_exit_code']==1 and b'fresh default kernel accepts'in read(guarded(work/'check/fresh-kernel/stdout.txt'))
 for row in load(work/'subject.json')['sources']:
  raw=read(guarded(work/'project'/(row['module'].replace('.','/')+'.lean')));expected=read(guarded(F/'model'/(row['module'].replace('.','/')+'.lean')))
  if workname=='benign1' and row['module']=='Core038.Migrations':expected+=b'\n-- Benign changed migration source.\n'
  assert raw==expected
 positive.append({'work':workname,'run':run,'root_count':40,'transitive_declarations':d['export_policy']['declaration_count'],'result_sha256':sha(read(guarded(work/'check/result.json'))),'literal_invalid_proof_rejected':True})
semantic=[]
for case in ['schema-order','skip-retire','skip-source-checks','ignore-requirements','sequential-fields','omit-unchanged','count-first','skip-globals','drop-used']:
 p=guarded(E/('migration-model-control-'+case+'.json'));d=load(p)
 assert d['case']==case and d['rejected_at_actual_selected_theorem']is True and byrun[d['run']]['exit_code']==1 and byrun[d['run']]['stop_reason']is None
 work=guarded(P/'migration-model-checks'/d['work']);source=guarded(work/'project'/(d['module'].replace('.','/')+'.lean'))
 assert sha(read(source))==d['source_sha256']
 raw=read(guarded(work/(d['module']+'.stdout.txt')));assert sha(raw)==d['stdout_sha256']
 assert any(d['theorem_line_interval'][0]<=n<d['theorem_line_interval'][1]for n in d['actual_error_lines'])
 assert not any(v in raw for v in [b'heartbeat',b'Variable name',b'ModelControlAnchor'])
 semantic.append(d);paths.append(p)
audit_controls=[]
for case,workname,run,message in [('wrong-root','wrong-root2','migration-model-wrong-root002',b'Wrong expected theorem type'),('axiom-root','axiom3','migration-model-axiom-root003',b'Unexpected transitive axiom')]:
 assert byrun[run]['exit_code']==1 and byrun[run]['stop_reason']is None
 work=guarded(P/'migration-model-checks'/workname)
 assert load(work/'check/lean-Core038-MigrationChecks/result.json')['exit_code']==0 and load(work/'check/lean-Audit/result.json')['exit_code']==1
 raw=read(guarded(work/'check/lean-Audit/stdout.txt'));assert message in raw and b'heartbeat'not in raw
 if case=='axiom-root':assert b'injectedMigrationUsed'in raw
 audit_controls.append({'case':case,'work':workname,'run':run,'diagnostic':message.decode(),'stdout_sha256':sha(raw)})
native_work=guarded(P/'migration-native-comparison/native3');native=load(native_work/'result.json');native_plan=load(F/'inputs/migration-native-001.json')
assert byrun['migration-native-compare003']['exit_code']==0 and byrun['migration-native-compare003']['stop_reason']is None
assert native['plan_sha256']==sha(read(F/'inputs/migration-native-001.json')) and native['binary_sha256']==native_plan['binary_sha256']
assert len(native['cases'])==len(native_plan['cases'])==14
assert load(native_work/'plan.json')==native_plan
assert read(native_work/'controller.py')==read(F/'inputs/migration_native_compare.py')
for result,case in zip(native['cases'],native_plan['cases'],strict=True):
 root=guarded(native_work/case['name']);raw=read(root/'apply.stdout.txt');record=json.loads(raw)
 assert result['case']==case['name'] and result['output_sha256']==sha(raw)
 assert record['result']==result['result']==case['result'] and result['complete_native_output_permutation_equal']is True
 code=0 if case['result']=='MIGRATED'else 1
 assert load(root/'apply.command.json')['exit_code']==load(root/'apply-permuted.command.json')['exit_code']==code
 assert raw==read(root/'apply-permuted.stdout.txt') and result['claims']==case['claims']
 for key in ['source','target','facts']:assert load(root/(key+'.json'))==case[key]
 assert load(root/'facts-permuted.json')==list(reversed(case['facts']))
 if 'values'in case:assert record['entities']==case['values']
 for key in ['rule','count']:
  if key in case:assert record[key]==case[key]
 if 'example_count'in case:assert len(record['entities'])==case['example_count']
 for key in ['source','target']:
  assert load(root/(key+'-schema.command.json'))['exit_code']==0
  assert read(root/(key+'-schema.stdout.txt')).decode().strip()==result[key+'_schema']
 migration=load(root/'migration.json');expected=dict(case['migration']);expected.update(source=result['source_schema'],target=result['target_schema'],name='migration_'+case['name'].replace('-','_'));assert migration==expected
for folder in ['allocation-phase26-source-001','migration-binding-source-001','migration-catalog-source-001','migration-catalog-source-002','migration-catalog-source-003','migration-audit-parser-source-001','migration-schema-order-control-source-001','migration-native-source-001','migration-native-source-002']:paths.extend(walk(E/folder))
for name in sorted(os.listdir(guarded(E))):
 if re.fullmatch(r'(?:cleanup(?:139|146|150|151|152|153|154|155|156|157|159)-.*|migration-model-.*|migration-audit-postcheck-.*)[.]json',name):paths.append(guarded(E/name))
for name in ['run.py','allocation.json','allocation-phase26.md','test_allocation_phase26.py','migration-model-001.json','migration-model-roots.json','migration-retention-policy.json','migration_model_gate.py','migration_model_retain.py','verify_migration_control.py','migration-native-001.json','migration_native_compare.py','migration_model_diagnose.py','migration_audit_diagnose.py','model_gate.py','semantic-model-tools.json','profile-production-evidence160.json','cleanup139.py','cleanup146.py']+[f'allocation-phase{n}.json'for n in range(2,27)]+[f'cleanup{n}.py'for n in [150,151,152,153,154,155,156,157,159]]:
 paths.append(guarded(F/'inputs'/name))
paths.append(guarded(E/'ARCHIVE.md'))
for module in load(F/'inputs/migration-model-001.json')['model_modules']:paths.append(guarded(F/'model'/(module.replace('.','/')+'.lean')))
paths.extend([guarded(E/'current-native-quality-015.json'),guarded(E/quality['files_manifest']['path']),guarded(E/'boundary-coverage-sources-001/index.json')])
entries=[];payloads={}
for path in sorted(set(paths),key=str):
 size,h,limit=digest(path);member=h+'.payload';payloads.setdefault(member,(path,limit))
 entries.append({'path':str(path),'root_id':'private'if path.is_relative_to(P)else'repository','relative_path':str(path.relative_to(P if path.is_relative_to(P)else R)),'bytes':size,'sha256':h,'mode':stat.S_IMODE(path.stat().st_mode),'archive_member':member,'file_limit_bytes':limit})
out=guarded(E/'migration-model-pilot-001');archive=guarded(stage/'inputs.tar.xz')
transport_order={row['expected_sha256']+'.payload':i for i,row in enumerate(policy['proof_transport_scope'])}
ordered=sorted(payloads.items(),key=lambda item:(0,transport_order[item[0]])if item[0]in transport_order else(1,item[0]))
members=[]
with tarfile.open(archive,'w:xz',preset=8)as tar:
 for name,(path,limit)in ordered:
  size,h,_=digest(path);info=tarfile.TarInfo(name);info.size=size;info.mode=0o600;info.mtime=0
  with path.open('rb')as stream:tar.addfile(info,stream)
  members.append({'name':name,'bytes':size,'sha256':h,'file_limit_bytes':limit})
with tarfile.open(archive,'r:xz')as tar:
 assert tar.getnames()==[row['name']for row in members]
 for row in members:
  h=hashlib.sha256();size=0
  with tar.extractfile(row['name'])as stream:
   for block in iter(lambda:stream.read(65536),b''):
    size+=len(block);assert size<=row['file_limit_bytes'];h.update(block)
  assert (size,h.hexdigest())==(row['bytes'],row['sha256'])
for row in entries:
 path=guarded(Path(row['path']));assert digest(path)[:2]==(row['bytes'],row['sha256']) and stat.S_IMODE(path.stat().st_mode)==row['mode']
size,h,_=digest(archive)
manifest={'format':'core038.migration-model-retention.v1','entries':entries,'members':members,'archive_bytes':size,'archive_sha256':h,'closures':closures,'subjects':subjects,'controller_sha256':sha(read(guarded(Path(__file__)))),'compression':policy['archive'],'proof_transport_policy':ref('inputs/migration-retention-policy.json'),'scope':'Complete actual model/controller/catalog versions, commands, diagnostics and full valid/invalid proof exports, including original elaboration, timeout, catalog/parser, admission and quota failures without promotion. Cached diagnostics confer no proof acceptance. All native attempts are retained; final14 finite cases compare selected values/status/counts and complete native outputs under input permutation. This does not establish a general native/model relation. Compiled products remain private; the failed partial checker is losslessly preserved at the exact private gzip path in cleanup155. Historical gzip/raw-proof restoration ledgers preserve original bytes and outcomes; restore raw paths before historical consumers.'}
out.mkdir(mode=0o700,exist_ok=False)
with archive.open('rb') as source,guarded(out/'inputs.tar.xz').open('xb') as target:
 for block in iter(lambda:source.read(65536),b''):target.write(block)
assert digest(out/'inputs.tar.xz')[:2]==(size,h)
guarded(out/'manifest.json').write_text(json.dumps(manifest,separators=(',',':'))+'\n')
index={'format':'core038.migration-model-result.v1','source_git_parent':'44f6bb3a3b62c5e1774a083283ddfdf45c070e81','plan':ref('inputs/migration-model-001.json'),'expected_roots':ref('inputs/migration-model-roots.json'),'retention':ref('evidence/migration-model-pilot-001/manifest.json'),'native_quality':ref('evidence/current-native-quality-015.json'),'checks':closures,'positive_checks':positive,'universal_roots':7,'closed_roots':33,'native_cases':native['cases'],'effective_semantic_controls':semantic,'audit_controls':audit_controls,'allocation':ref('inputs/allocation-phase26.json'),'allocation_controls':6,'allocation_frame':ref('evidence/allocation-phase26-source-001/frame.json'),'retention_run':own_run,'native_source_changed':False,'native_correspondence':'unestablished','whole_product_complete':False,'completed_tasks':15,'total_tasks':37,'scope':'Independent pure applyMigration candidate over supplied normalized programs and decoded complete rows. Does not implement transform_one, native admission/normalization, exact errors/report encoding or native-source correspondence. Fourteen finite native cases do not establish whole-program/observation equivalence. Actual-source P1-P8, full language, latency/lifecycle and release remain required.'}
guarded(E/'migration-model-001.json').write_text(json.dumps(index,indent=2)+'\n');verify(R,E,quality['files_manifest'])
print(json.dumps({'files':len(entries),'unique_payloads':len(members),'archive_bytes':size,'supervised_precursors':len(closures),'model_subjects':len(subjects),'universal_roots':7,'closed_roots':33,'native_case_count':len(native['cases']),'effective_semantic_controls':len(semantic),'whole_product_complete':False}))
