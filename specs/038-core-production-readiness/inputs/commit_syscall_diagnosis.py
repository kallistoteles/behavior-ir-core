"""Profile a fresh unchanged native cohort; no product-latency conclusion."""
import hashlib,json,subprocess,sys,time
from decimal import Decimal
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from endpoint_baseline import checked,executable_digest,environment,validate_result
from source_manifest import verify
sha=lambda b:hashlib.sha256(b).hexdigest()
plan=json.loads(read(guarded(F/'inputs/commit-syscall-diagnosis.json')))
quality=json.loads(read(guarded(E/'current-native-quality-013.json')));verify(R,E,quality['files_manifest'])
subject=json.loads(read(guarded(E/'publication-check-once-build001-subject.json')))
assert subject['files_manifest']==quality['files_manifest']
for name in ['canonical-031','publication-check-once-build001']:
 r=json.loads(read(guarded(E/name/'receipt.json')));a=json.loads(read(guarded(E/(name+'-source-after.json'))))
 assert r['exit_code']==0 and r['stop_reason'] is None and r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and a['source_unchanged']
project,_=checked(plan['binary_project']);binary=guarded(project/'endpoint.exe')
assert executable_digest(binary)==plan['binary_sha256']
tracer=guarded(Path(plan['tracer']));tracer_real=tracer
tracer_sha=executable_digest(tracer_real)
out=guarded(P/'commit-syscall-diagnosis001');out.mkdir(mode=0o700,exist_ok=False)
version=subprocess.run([str(tracer),'--version'],capture_output=True,timeout=10,check=True)
guarded(out/'tracer-version.stdout.txt').write_bytes(version.stdout);guarded(out/'tracer-version.stderr.txt').write_bytes(version.stderr)
root=guarded(P/'tmp/endpoint-syscall037-n256-h8');assert not root.exists()
summary=guarded(out/'syscalls.txt')
argv=[str(tracer),'-f','-c','-w','-U','total-time,calls,errors,name','-o',str(summary),str(binary),'run',str(root),str(plan['population']),str(plan['history']),str(plan['warmup']),str(plan['samples'])]
started=time.monotonic_ns();child=subprocess.run(argv,cwd=project,env=environment(),capture_output=True,timeout=1200)
guarded(out/'stdout.txt').write_bytes(child.stdout);guarded(out/'stderr.txt').write_bytes(child.stderr)
command={'argv':argv,'exit_code':child.returncode,'process_wall_ns':time.monotonic_ns()-started,'tracer_path':str(tracer_real),'tracer_sha256':tracer_sha,'binary_sha256':plan['binary_sha256']}
guarded(out/'command.json').write_text(json.dumps(command,indent=2)+'\n');assert child.returncode==0
raw=read(guarded(root/'result.json'));value=json.loads(raw);validate_result(value,plan)
rows=[]
for line in read(summary).decode().splitlines():
 fields=line.split()
 if len(fields) not in [3,4] or not fields[0][0:1].isdigit():continue
 seconds=Decimal(fields[0]);calls=int(fields[1]);errors=int(fields[2]) if len(fields)==4 else 0
 rows.append({'syscall':fields[-1],'wall_ns':int(seconds*10**9),'calls':calls,'errors':errors})
assert rows and len({v['syscall'] for v in rows})==len(rows)
total=next(v for v in rows if v['syscall']=='total');calls=[v for v in rows if v['syscall']!='total']
assert total['calls']==sum(v['calls'] for v in calls) and total['errors']==sum(v['errors'] for v in calls)
result={'format':'core038.commit-syscall-diagnosis.v1','plan_sha256':sha(read(guarded(F/'inputs/commit-syscall-diagnosis.json'))),'command':command,'native_source_manifest':quality['files_manifest'],
 'native_result':value,'native_result_sha256':sha(raw),'syscall_summary_sha256':sha(read(summary)),'syscalls':rows,
 'measured_endpoint_sum_ns':sum(v['complete_ns'] for v in value['samples']),
 'scope':plan['interpretation'],'controller_sha256':sha(read(guarded(Path(__file__)))),'whole_product_complete':False}
p=guarded(E/'commit-syscall-diagnosis-001.json');assert not p.exists();p.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'cohort_syscall_wall_ns':total['wall_ns'],'measured_endpoint_sum_ns':result['measured_endpoint_sum_ns'],'whole_product_complete':False}))
