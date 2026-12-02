"""Run representative read semantics and full replay through the unchanged native CLI."""
import hashlib,json,os,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from endpoint_baseline import executable_digest
plan_path=guarded(F/'inputs/read-native-001.json');plan=json.loads(read(plan_path));binary=guarded(Path(plan['binary']));assert executable_digest(binary)==plan['binary_sha256']
name=sys.argv[1];assert name.replace('-','').isalnum();work=guarded(P/'read-native-comparison'/name);work.mkdir(mode=0o700,parents=True,exist_ok=False)
guarded(work/'controller.py').write_bytes(read(guarded(Path(__file__))));guarded(work/'plan.json').write_bytes(read(plan_path))
rows=[]
for case in plan['cases']:
 root=guarded(work/case['name']);root.mkdir();module=guarded(root/'module.json');request=guarded(root/'request.json')
 if case['name'].startswith('overflow-'):
  role=case['name'].split('-',1)[1];assert case['request'][role]['p']['x']=='INT_MAX';case['request'][role]['p']['x']=2**63-1
 module.write_text(json.dumps(case['module'])+'\n');request.write_text(json.dumps(case['request'])+'\n')
 def call(label,args):
  argv=[str(binary),*args];child=subprocess.run(argv,cwd=R,capture_output=True,timeout=30)
  assert len(child.stdout)<=32*1024**2 and len(child.stderr)<=32*1024**2
  guarded(root/(label+'.stdout.json')).write_bytes(child.stdout);guarded(root/(label+'.stderr.txt')).write_bytes(child.stderr)
  guarded(root/(label+'.command.json')).write_text(json.dumps({'argv':argv,'exit_code':child.returncode})+'\n')
  return child
 child=call('read',['read',str(module),str(request)]);record=json.loads(child.stdout)
 assert record.get('result')==case['status'],(case['name'],record)
 assert child.returncode==(0 if case['status']=='VALUE'else 2),(case['name'],child.returncode)
 if 'value'in case:assert record.get('value')==case['value'],(case['name'],record)
 if case.get('emptyObservations'):assert record.get('derived')==[] and record.get('observed')==[]
 assert isinstance(record.get('record_id'),str) and record['record_id'].startswith('read:sha256:')
 replay=call('replay',['read-replay',str(module),str(root/'read.stdout.json')]);reproduced=json.loads(replay.stdout)
 assert replay.returncode==0 and reproduced.get('matches')is True,(case['name'],reproduced)
 rows.append({'case':case['name'],'result':record['result'],'record_id':record['record_id'],'claims':case['claims'],'boundary_only':case.get('boundaryOnly',False),'full_native_record_replay_matches':True,'record_sha256':hashlib.sha256(child.stdout).hexdigest()})
assert executable_digest(binary)==plan['binary_sha256']
result={'format':'core038.read-native-comparison.v1','cases':rows,'binary_sha256':plan['binary_sha256'],'plan_sha256':hashlib.sha256(read(plan_path)).hexdigest(),'scope':plan['comparison'],'native_source_changed':False,'native_correspondence':'unestablished','whole_product_complete':False}
guarded(work/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'cases':len(rows),'all_full_native_replays_match':True,'whole_product_complete':False}))
