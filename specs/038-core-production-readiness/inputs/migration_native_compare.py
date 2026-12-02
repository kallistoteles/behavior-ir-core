"""Finite plain native migration comparisons and complete input-permutation determinism."""
import copy,hashlib,json,re,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from endpoint_baseline import executable_digest
name=sys.argv[1];assert re.fullmatch('[a-z0-9-]+',name)
plan_path=guarded(F/'inputs/migration-native-001.json');plan=json.loads(read(plan_path));binary=guarded(Path(plan['binary']));assert executable_digest(binary)==plan['binary_sha256']
work=guarded(P/'migration-native-comparison'/name);work.mkdir(mode=0o700,parents=True,exist_ok=False)
guarded(work/'controller.py').write_bytes(read(guarded(Path(__file__))));guarded(work/'plan.json').write_bytes(read(plan_path))
rows=[]
for case in plan['cases']:
 root=guarded(work/case['name']);root.mkdir()
 for key in ['source','target','facts']:guarded(root/(key+'.json')).write_text(json.dumps(case[key])+'\n')
 def call(label,args):
  argv=[str(binary),*map(str,args)];child=subprocess.run(argv,cwd=R,capture_output=True,timeout=30)
  assert len(child.stdout)<=32*1024**2 and len(child.stderr)<=32*1024**2
  for suffix,raw in [('stdout.txt',child.stdout),('stderr.txt',child.stderr)]:guarded(root/(label+'.'+suffix)).write_bytes(raw)
  guarded(root/(label+'.command.json')).write_text(json.dumps({'argv':argv,'exit_code':child.returncode})+'\n')
  return child
 hashes={}
 for key in ['source','target']:
  child=call(key+'-schema',['schema-hash',root/(key+'.json')]);value=child.stdout.decode().strip();assert child.returncode==0 and re.fullmatch('sha256:[0-9a-f]{64}',value),(case['name'],key,child.stdout,child.stderr);hashes[key]=value
 m=copy.deepcopy(case['migration']);assert m['source']=='$source_schema'and m['target']=='$target_schema';m.update(source=hashes['source'],target=hashes['target']);m['name']='migration_'+case['name'].replace('-','_')
 migration=guarded(root/'migration.json');migration.write_text(json.dumps(m)+'\n')
 args=['migration','apply',root/'source.json',root/'target.json',migration]
 child=call('apply',args+[root/'facts.json']);out=json.loads(child.stdout)
 assert out.get('result')==case['result'],(case['name'],out)
 assert child.returncode==(0 if case['result']=='MIGRATED'else 1),(case['name'],child.returncode)
 if 'values'in case:assert out.get('entities')==case['values'],(case['name'],out)
 for key in ['rule','count']:
  if key in case:assert out.get(key)==case[key],(case['name'],out)
 if 'example_count'in case:assert len(out['entities'])==case['example_count']
 reversed_facts=guarded(root/'facts-permuted.json');reversed_facts.write_text(json.dumps(list(reversed(case['facts'])))+'\n')
 repeated=call('apply-permuted',args+[reversed_facts]);assert repeated.returncode==child.returncode and repeated.stdout==child.stdout,(case['name'],'complete output differs under input permutation')
 rows.append({'case':case['name'],'result':out['result'],'claims':case['claims'],'complete_native_output_permutation_equal':True,'output_sha256':hashlib.sha256(child.stdout).hexdigest(),'source_schema':hashes['source'],'target_schema':hashes['target']})
assert executable_digest(binary)==plan['binary_sha256']
result={'format':'core038.migration-native-comparison.v1','cases':rows,'binary_sha256':plan['binary_sha256'],'plan_sha256':hashlib.sha256(read(plan_path)).hexdigest(),'scope':plan['scope'],'native_source_changed':False,'native_correspondence':'unestablished','whole_product_complete':False}
guarded(work/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'cases':len(rows),'all_complete_native_outputs_equal_under_permutation':True,'whole_product_complete':False}))
