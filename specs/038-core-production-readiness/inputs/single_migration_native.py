"""Finite actual transform_one API observations, not a native refinement proof."""
import hashlib,json,os,re,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from endpoint_baseline import executable_digest
sha=lambda raw:hashlib.sha256(raw).hexdigest()
name=sys.argv[1];assert re.fullmatch('[a-z0-9-]+',name)
work=guarded(P/'single-migration-native'/name);work.mkdir(mode=0o700,parents=True,exist_ok=False)
plan_path=guarded(F/'inputs/single-migration-native-001.json');plan=json.loads(read(plan_path));tools=json.loads(read(guarded(F/'inputs/tools.json')))
for path,target in [(Path(__file__),'controller.py'),(plan_path,'plan.json'),(F/'inputs/single_migration_native.rs','main.rs')]:guarded(work/target).write_bytes(read(guarded(path)))
for row in plan['libraries']:assert sha(read(guarded(Path(row['path']))))==row['sha256']
rustc=tools['native']['rustc'];assert executable_digest(Path(rustc['path']))==rustc['sha256']
def call(label,argv):
 child=subprocess.run(list(map(str,argv)),cwd=R,capture_output=True,timeout=120)
 assert len(child.stdout)<=32*1024**2 and len(child.stderr)<=32*1024**2
 for suffix,raw in [('stdout.txt',child.stdout),('stderr.txt',child.stderr)]:guarded(work/(label+'.'+suffix)).write_bytes(raw)
 guarded(work/(label+'.command.json')).write_text(json.dumps({'argv':list(map(str,argv)),'exit_code':child.returncode})+'\n')
 assert child.returncode==0,(label,child.stdout,child.stderr)
 return child
binary=guarded(work/'probe.exe');argv=[rustc['path'],'--edition=2024','--crate-name','single_migration_native','-C','opt-level=1','-C','overflow-checks=yes','-C','debug-assertions=yes','-C','target-cpu=x86-64','-C','linker='+tools['native']['cc']['path'],'-L','dependency='+plan['dependency_directory']]
for row in plan['libraries']:argv+=['--extern',row['crate']+'='+row['path']]
argv+=[str(work/'main.rs'),'-o',str(binary)];call('compile',argv)
results=[]
for case in plan['cases']:
 original=None
 for version,sorted_keys in [('original',False),('reordered',True)]:
  packet={'source':json.dumps(case['source'],sort_keys=sorted_keys),'target':json.dumps(case['target'],sort_keys=sorted_keys),'migration':case['migration'],'entity':case['entity'],'value':case['value']}
  if 'apply_source'in case:packet['apply_source']=json.dumps(case['apply_source'],sort_keys=sorted_keys)
  path=guarded(work/(case['name']+'-'+version+'.json'));path.write_text(json.dumps(packet)+'\n')
  child=call(case['name']+'-'+version,[binary,path]);value=json.loads(child.stdout)
  assert value['result']==case['result'],(case['name'],value)
  for key in ['value','rule','count','entities']:
   if key in case['expected']:assert value[key]==case['expected'][key],(case['name'],key,value)
  if original is None:original=child.stdout
  else:assert child.stdout==original,(case['name'],'complete output differs with module object-key ordering')
 results.append({'case':case['name'],'result':case['result'],'claims':case['claims'],'complete_repeated_outputs_equal':True,'output_sha256':sha(original)})
for row in plan['libraries']:assert sha(read(guarded(Path(row['path']))))==row['sha256']
result={'format':'core038.single-migration-native-result.v1','cases':results,'plan_sha256':sha(read(plan_path)),'binary_sha256':executable_digest(binary),'rustc':rustc,'libraries':plan['libraries'],'native_source_changed':False,'native_correspondence':'unestablished','whole_product_complete':False,'scope':plan['scope']}
guarded(work/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'cases':len(results),'all_complete_repeated_outputs_equal':True,'native_correspondence':'unestablished'}))
