"""Run a tiny source-bound normal/profile cohort after exact native restoration."""
import hashlib,json,subprocess,sys,time
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from source_manifest import verify
from endpoint_baseline import checked,executable_digest,environment,validate_result
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(read(guarded(p)))
mode,label=sys.argv[1:];assert mode in ['run','restart'] and label in ['base','profile']
plan=load(F/'inputs/phase-profile-001.json');quality=load(F/plan['published_quality']);verify(R,E,quality['files_manifest'])
restored=load(E/'phase-profile-source-restored-001.json')
assert restored['all_native_inputs_match_published'] and restored['published_source_manifest']==quality['files_manifest']
name=plan['baseline_project'] if label=='base' else plan['instrumented_project']
project,subject=checked(name);build=load(project/'build-result.json');binary=guarded(project/'endpoint.exe')
assert executable_digest(binary)==build['binary_sha256'] and sha(read(guarded(project/'subject.json')))==build['subject_sha256']
build_run='constructed-history-candidate-build001' if label=='base' else 'phase-profile-build001'
receipt=load(E/build_run/'receipt.json');after=load(E/(build_run+'-source-after.json'));built=load(E/(build_run+'-subject.json'))
assert receipt['exit_code']==0 and receipt['stop_reason'] is None and receipt['tree_empty'] and receipt['group_empty'] and not receipt['leftovers_killed'] and after['source_unchanged']
expected=quality['files_manifest'] if label=='base' else restored['instrumented_source_manifest']
assert built['files_manifest']==expected
if label=='base':assert build['binary_sha256']==plan['baseline_binary_sha256']
else:assert build['binary_sha256']!=plan['baseline_binary_sha256']
out=guarded(P/'phase-profile-runs001');out.mkdir(mode=0o700,exist_ok=True)
prefix=label+'-'+mode
for suffix in ['.command.json','.stdout.txt','.stderr.txt','.result.json']:assert not guarded(out/(prefix+suffix)).exists()
root=guarded(P/'tmp'/('endpoint-phase-profile-'+label+'-n256-h8'));case=plan['case']
if mode=='run':
 assert not root.exists()
 argv=[str(binary),'run',str(root),str(case['population']),str(case['history']),str(case['warmup']),str(case['samples'])]
else:
 assert root.is_dir()
 argv=[str(binary),'restart',str(root)]
started=time.monotonic_ns();child=subprocess.run(argv,cwd=project,env=environment(),capture_output=True,timeout=1200)
guarded(out/(prefix+'.stdout.txt')).write_bytes(child.stdout);guarded(out/(prefix+'.stderr.txt')).write_bytes(child.stderr)
command={'argv':argv,'exit_code':child.returncode,'process_wall_ns':time.monotonic_ns()-started,'binary_sha256':build['binary_sha256'],'compiled_native_source_manifest':built['files_manifest'],'runtime_native_source_manifest':quality['files_manifest']}
guarded(out/(prefix+'.command.json')).write_text(json.dumps(command,indent=2)+'\n');assert child.returncode==0
result_path=guarded(root/('result.json' if mode=='run' else 'restart-result.json'));raw=read(result_path);native=json.loads(raw)
if mode=='run':validate_result(native,case)
else:
 assert native['exact_original_response'] and native['no_append']
 prior=load(out/(label+'-run.result.json'));assert native['history']==prior['native_result']['final_history']
lines=[line[len('CORE038_TRACE '):] for line in child.stderr.decode().splitlines() if line.startswith('CORE038_TRACE ')]
if label=='base':assert not lines;rows=[]
else:
 assert len(lines)==1,('PhaseTraceReportCount',len(lines))
 rows=json.loads(lines[0]);assert rows and isinstance(rows,list)
 assert len({(v['stage'],v['area'],v['tag']) for v in rows})==len(rows)
 for v in rows:
  assert set(v)=={'stage','area','tag','calls','wall_ns'}
  assert v['stage'] in plan['stages'] and v['area'] in plan['areas'] and type(v['calls']) is int and v['calls']>0 and type(v['wall_ns']) is int and v['wall_ns']>=0
 if mode=='run':
  for stage in ['prepare','commit','delivery']:
   total=[v for v in rows if v['stage']==stage and v['area']=='total' and v['tag']==stage]
   assert len(total)==1 and total[0]['calls']==case['samples'],('PhaseContextCount',stage,total)
result={'format':'core038.native-phase-profile-run.v1','mode':mode,'label':label,'case':case,'root':str(root),'binary_sha256':build['binary_sha256'],'command':command,'native_result':native,'native_result_sha256':sha(raw),'trace_rows':rows,'plan_sha256':sha(read(guarded(F/'inputs/phase-profile-001.json'))),'controller_sha256':sha(read(guarded(Path(__file__)))),'scope':plan['interpretation'],'whole_product_complete':False}
guarded(out/(prefix+'.result.json')).write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'mode':mode,'label':label,'samples':case['samples'],'trace_rows':len(rows),'diagnostic_only':True,'whole_product_complete':False}))
