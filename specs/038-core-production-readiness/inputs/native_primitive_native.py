"""Finite normal production API primitive check; no whole-source proof claim."""
import hashlib,json,os,re,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from source_manifest import verify
from endpoint_baseline import executable_digest
sha=lambda x:hashlib.sha256(x).hexdigest()
name=sys.argv[1];assert re.fullmatch('[a-z0-9-]+',name)
plan_path=guarded(F/'inputs/native-primitive-native-001.json');plan=json.loads(read(plan_path));tools=json.loads(read(F/'inputs/tools.json'))
run=plan['source_run'];receipt=json.loads(read(E/run/'receipt.json'));after=json.loads(read(E/(run+'-source-after.json')))
assert receipt['tree_empty']is True and receipt['group_empty']is True and after['source_unchanged']is True
assert receipt['exit_code']==-9 and receipt['stop_reason']=='WallLimit'
subject=json.loads(read(E/(run+'-subject.json')));verify(R,E,subject['files_manifest'])
owner=plan['source_owner'];assert sha(read(guarded(R/owner['path'])))==owner['sha256']
for row in plan['libraries']:assert len(read(guarded(Path(row['path']))))==row['bytes']and sha(read(guarded(Path(row['path']))))==row['sha256']
rustc=tools['native']['rustc'];assert executable_digest(guarded(Path(rustc['path'])))==rustc['sha256']
work=guarded(P/'native-primitive-native'/name);work.mkdir(mode=0o700,parents=True,exist_ok=False)
for path,target in [(Path(__file__),'controller.py'),(plan_path,'plan.json'),(F/'inputs/native_primitive_native.rs','main.rs')]:guarded(work/target).write_bytes(read(guarded(path)))
def call(label,argv):
 argv=list(map(str,argv));child=subprocess.run(argv,cwd=R,capture_output=True,timeout=120)
 assert len(child.stdout)<=32*1024**2 and len(child.stderr)<=32*1024**2
 for suffix,raw in [('stdout.txt',child.stdout),('stderr.txt',child.stderr)]:guarded(work/(label+'.'+suffix)).write_bytes(raw)
 guarded(work/(label+'.command.json')).write_text(json.dumps({'argv':argv,'exit_code':child.returncode})+'\n')
 if child.returncode:print(child.stdout.decode(errors='replace'));print(child.stderr.decode(errors='replace'));raise SystemExit(child.returncode)
 return child
binary=guarded(work/'probe.exe');argv=[rustc['path'],'--edition=2024','--crate-name','native_primitive_probe','-C','opt-level=1','-C','overflow-checks=yes','-C','debug-assertions=yes','-C','target-cpu=x86-64','-C','linker='+tools['native']['cc']['path'],'-L','dependency='+plan['dependency_directory']]
for row in plan['libraries']:argv+=['--extern',row['crate']+'='+row['path']]
argv+=[work/'main.rs','-o',binary];call('compile',argv);child=call('matrix',[binary]);value=json.loads(child.stdout)
assert set(value)=={'format','numeric','pairs_per_descriptor','descriptor_samples','base_hex','alternate_hex'}
assert value['format']=='core038.native-primitive-matrix.v1'and value['numeric']==[False,True,True,False]and value['pairs_per_descriptor']==65536 and value['descriptor_samples']==2
positions=[{i for i in range(8)if (a//(2**i))%2}for a in range(256)]
expected=''.join(format(sum(2**j for j in range(4)if positions[a].intersection(positions[b+j])),'x')for a in range(256)for b in range(0,256,4))
assert len(expected)==16384 and value['base_hex']==expected and value['alternate_hex']==expected
for row in plan['libraries']:assert sha(read(guarded(Path(row['path']))))==row['sha256']
verify(R,E,subject['files_manifest'])
result={'format':'core038.native-primitive-native-result.v1','numeric_cases':4,'permission_pairs_per_descriptor':65536,'descriptor_samples':2,'permission_call_count':131072,'all_observed_results_match':True,'complete_packed_matrix_bytes':len(child.stdout),'complete_packed_matrix_sha256':sha(child.stdout),'source_owner':owner,'source_run':run,'source_run_is_full_quality_pass':False,'libraries':plan['libraries'],'rustc':rustc,'binary_sha256':executable_digest(binary),'scope':plan['scope'],'native_correspondence':'unestablished','whole_product_complete':False}
guarded(work/'result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
