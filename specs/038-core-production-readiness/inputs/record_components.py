"""Measure existing native record operations; never modify native implementation."""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from source_manifest import verify
from endpoint_baseline import executable_digest,environment
from endpoint_retain import walk,digest
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(read(guarded(p)))
def inventory(root):
 return [{'path':str(p.relative_to(root)),'bytes':digest(p)[0],'sha256':digest(p)[1],'mode':p.stat().st_mode & 0o777} for p in walk(root)]
mode=sys.argv[1];assert mode in ['red','complete']
planpath=guarded(F/'inputs/record-components-001.json');plan=load(planpath)
quality=load(E/'current-native-quality-014.json');verify(R,E,quality['files_manifest'])
receipt=load(E/plan['library_build_run']/'receipt.json');after=load(E/(plan['library_build_run']+'-source-after.json'))
assert receipt['exit_code']==0 and receipt['stop_reason'] is None and receipt['tree_empty'] and receipt['group_empty'] and not receipt['leftovers_killed'] and after['source_unchanged']
assert load(E/(plan['library_build_run']+'-subject.json'))['files_manifest']==plan['library_compiled_source_manifest']
fixture=guarded(Path(plan['fixture']['path']));raw=read(fixture)
assert len(raw)==plan['fixture']['bytes'] and sha(raw)==plan['fixture']['sha256']
log=read(guarded(Path(plan['library_build_log']))).decode()
for key,flag in [('engine_rlib','behavior_engine'),('serde_rlib','serde_json')]:assert '--extern '+flag+'='+plan[key] in log
libraries=[]
deps=guarded(Path(plan['engine_rlib']).parent)
for p in sorted(deps.iterdir()):
 if p.name in ['parameters.bin','compression_prover_key.bin']:continue
 p=guarded(p)
 if p.suffix=='.rlib':libraries.append({'path':str(p),'bytes':p.stat().st_size,'sha256':executable_digest(p)})
out=guarded(P/('record-components-'+mode+'001'));out.mkdir(mode=0o700,exist_ok=False)
root=guarded(Path(plan['root']));before=inventory(root)
env=environment();env.update(CORE038_COMPONENT_FIXTURE=str(fixture),CORE038_COMPONENT_HASH=plan['fixture']['expected_record_hash'])
commands=[]
def command(label,argv):
 started=time.monotonic_ns();child=subprocess.run(argv,cwd=R,env=env,capture_output=True,timeout=plan['timeout_seconds'])
 for suffix,raw in [('.stdout.txt',child.stdout),('.stderr.txt',child.stderr)]:guarded(out/(label+suffix)).write_bytes(raw)
 row={'label':label,'argv':argv,'exit_code':child.returncode,'process_wall_ns':time.monotonic_ns()-started};commands.append(row)
 guarded(out/(label+'.command.json')).write_text(json.dumps(row,indent=2)+'\n')
 if child.returncode:raise SystemExit(child.returncode)
 return child
def compile(source,name,test=False):
 binary=guarded(out/name);argv=[plan['rustc'],*plan['release_flags'],'-L','dependency='+str(deps),'--extern','behavior_engine='+plan['engine_rlib'],'--extern','serde_json='+plan['serde_rlib'],str(F/'inputs'/source),'-o',str(binary)]
 if test:argv.append('--test')
 command('compile-'+name,argv);return binary
tests=compile('record_component_tests.rs','checks.exe',True)
assert mode=='complete'
command('checks',[str(tests),'--test-threads=1'])
binary=compile('record_component_bench.rs','components.exe')
child=command('measure',[str(binary),str(fixture),str(root),str(plan['fixture']['position']),plan['fixture']['expected_record_hash'],str(plan['warmup']),str(plan['samples'])])
result=json.loads(child.stdout)
assert result['operations']==plan['operations'] and result['warmup']==plan['warmup'] and result['samples']==plan['samples']
assert set(result['durations_ns'])==set(plan['operations'])
for values in result['durations_ns'].values():assert len(values)==plan['samples'] and all(type(v) is int and v>0 for v in values)
assert result['checks']['exact_clone'] and result['checks']['exact_journal_record'] and result['checks']['altered_record_unequal']
assert inventory(root)==before
verify(R,E,quality['files_manifest'])
result.update(format='core038.record-components.result.v1',plan_sha256=sha(read(planpath)),controller_sha256=sha(read(guarded(Path(__file__)))),commands=commands,libraries=libraries,runtime_native_source_manifest=quality['files_manifest'],library_compiled_source_manifest=plan['library_compiled_source_manifest'],root_inventory_unchanged=before,binary_sha256=executable_digest(binary),scope=plan['scope'],whole_product_complete=False)
guarded(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'operations':len(plan['operations']),'samples_each':plan['samples'],'root_unchanged':True,'whole_product_complete':False}))
