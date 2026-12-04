"""Short current-source latency feedback and exact matched persistence trace."""
import hashlib,json,math,os,sys,time
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from borrowed_candidate076 import checked,work as project
from endpoint_baseline import command,executable_digest
from guarded_inventory076 import walk_regular_files
from phase_profile_logic import require_closed,parse_io_trace
sha=lambda raw:hashlib.sha256(raw).hexdigest();load=lambda path:json.loads(read(path))
mode=sys.argv[1];assert mode in ['baseline','trace'];subject=checked();build=load(project/'build-result.json');binary=guarded(project/'endpoint.exe')
assert executable_digest(binary)==build['binary_sha256'] and sha(read(project/'subject.json'))==build['subject_sha256']
assert subject['native_source_manifest']==load(E/'current-native-quality-021.json')['files_manifest']
work=guarded(P/'feedback077001')
if mode=='baseline':work.mkdir(mode=0o700,exist_ok=False)
else:require_closed(load(E/'latency077-feedback001/receipt.json'),load(E/'latency077-feedback001-source-after.json'),{1})
controller=guarded(work/(mode+'-controller.py'));controller.write_bytes(read(Path(__file__)))
python='/nix/store/15120b86w96z11g40jksih7vmr49pqzb-python3-3.13.15-env/bin/python3'
outputs=[]
for population in ([2,256] if mode=='baseline' else [256]):
 label=mode+str(population);root=guarded(P/'tmp'/('feedback077-'+label));assert not root.exists()
 argv=[str(binary),'run',str(root),str(population),'8','0','2'];native=argv
 if mode=='trace':
  tracer=guarded(Path(load(F/'inputs/phase-profile-io-001.json')['tracer']));tracer_sha=executable_digest(tracer)
  assert tracer_sha==load(E/'commit-syscall-diagnosis-001.json')['command']['tracer_sha256']
  trace=guarded(work/'syscalls.txt');argv=[str(tracer),'-f','--always-show-pid','-qq','-ttt','-T','-yy','-s','4096','-e','trace=fsync,fdatasync,rename,renameat,renameat2','-o',str(trace),*native]
 started=time.monotonic_ns();command(work,label,argv,120)
 value=load(root/'result.json');assert value['full_original_eight_observations'] and value['sample_count']==2 and value['warmup']==0
 command(work,label+'-original-check',[python,'-B',str(F/'inputs/test_complete_endpoint074.py'),'result',str(root)],30)
 command(work,label+'-restart',[str(binary),'restart',str(root)],120)
 restart=load(root/'restart-result.json');assert restart['exact_original_response'] and restart['no_append'] and restart['history']==value['final_history']
 output=dict(label=label,population=population,history=8,samples=2,root=str(root),actual_command=argv,native_result=value,restart=restart,process_wall_ns=time.monotonic_ns()-started,diagnostic_target_met=value['p50_ns']<=50_000_000 and value['p95_ns']<=100_000_000)
 outputs.append(output)
 if mode=='trace':
  baseline=guarded(P/'tmp/feedback077-baseline256')
  def files(path):return {str(p.relative_to(path)):p for p in walk_regular_files(path) if p.name not in ['result.json','restart-result.json']}
  a,b=files(baseline),files(root);assert a.keys()==b.keys();compared=[]
  for name in sorted(a):
   raw=read(a[name]);assert raw==read(b[name]);compared.append(dict(path=name,bytes=len(raw),sha256=sha(raw)))
  syncs,renames,groups=parse_io_trace(read(trace).decode(),root,8)
  output.update(tracer_sha256=tracer_sha,trace_sha256=sha(read(trace)),matched_full_original_files=compared,sync_groups=groups,syncs=syncs,renames=renames)
checked();result=dict(format='core038.current-feedback077.v1',mode=mode,outputs=outputs,binary_sha256=build['binary_sha256'],source_subject_sha256=sha(read(project/'subject.json')),native_source_manifest=subject['native_source_manifest'],controller_sha256=sha(read(Path(__file__))),prospective_growth=dict(cache_bytes=1024**2,combined_temporary_bytes=12*1024**2,evidence_bytes=128*1024),scope='Two-operation diagnosis at the current unchanged Native source, with complete eight-original/Safety comparison and actual no-append restart. Small-sample quantiles and traced latency are not product acceptance or causal subtraction. Sync groups cover explicit file/directory persistence and rename calls; traced overlap is handled by disjoint path roles.',whole_product_complete=False)
target=guarded(work/(mode+'-result.json'));assert not target.exists();target.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(mode=mode,binary_sha256=build['binary_sha256'],cells=[dict(population=o['population'],p50_ms=o['native_result']['p50_ns']/1e6,p95_ms=o['native_result']['p95_ns']/1e6,exact_originals=True,restart_no_append=True) for o in outputs],sync_groups=outputs[0].get('sync_groups'))),flush=True)
if mode=='baseline' and not all(o['diagnostic_target_met'] for o in outputs):raise SystemExit(1)
