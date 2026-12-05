"""Preserve original clocks and selected amendment009 bounds; exact three-selector extension with fresh controls."""
import hashlib,json,os,resource,subprocess,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');S=P/'allocation-phase67-source001'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check,GateRunner37
from run import select_allocation,select_profile
from guarded_storage079 import observe,admit
from retention_io068 import sync_retained
sha=lambda b:hashlib.sha256(b).hexdigest()
assert not guarded(P/'active-tree.json').exists();guarded(S).mkdir(mode=0o700,exist_ok=False)
for n in ['phase67_continuation.py','test_allocation_phase67.py']:guarded(S/n).write_bytes(read(F/'inputs'/n))
before=read(F/'inputs/run.py');guarded(S/'run-before.py').write_bytes(before)
sync_retained([S/'phase67_continuation.py',S/'test_allocation_phase67.py',S/'run-before.py'],[S])
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
for kind,bound in [(resource.RLIMIT_AS,1024**3),(resource.RLIMIT_CPU,120),(resource.RLIMIT_CORE,0)]:resource.setrlimit(kind,(bound,bound))
allocation=select_allocation(F,'phase66');allocation_check(allocation);p,d=select_profile(F,'compiler-build10g');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=allocation);g.control_paths=(F,)
u,f=observe(g);growth=dict(cache_growth=4*1024**2,temporary_growth=1024**2,evidence_growth=64*1024,data_growth=64*1024);admit(g.limits,u,f,**growth)
originals={('allocation.json' if i==1 else 'allocation-phase'+str(i)+'.json'):read(F/'inputs'/('allocation.json' if i==1 else 'allocation-phase'+str(i)+'.json')) for i in range(1,67)}
prior=originals['allocation-phase66.json'];wanted=dict(json.loads(prior),format='core038.allocation.phase67.v1',engineering_cap_seconds=504000,predecessor=dict(path='inputs/allocation-phase66.json',sha256=sha(prior)))
assert wanted['engineering_cap_seconds']==json.loads(prior)['engineering_cap_seconds']+7200
target=guarded(F/'inputs/allocation-phase67.json');assert not target.exists();body=(json.dumps(wanted,indent=2)+'\n').encode();target.write_bytes(body)
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1');command=[sys.executable,'-B',str(F/'inputs/test_allocation_phase67.py')]
red=subprocess.run(command,capture_output=True,env=env,timeout=90)
for c,b in [('stdout',red.stdout),('stderr',red.stderr)]:guarded(S/('red.'+c+'.txt')).write_bytes(b)
assert red.returncode!=0 and b'UnknownAllocationPhase' in red.stderr and b'FileNotFoundError' not in red.stderr
expected=before.decode();frames=[("'phase65','phase66')","'phase65','phase66','phase67')"),("'phase66':'phase65'}","'phase66':'phase65','phase67':'phase66'}"),("'--phase65','--phase66')","'--phase65','--phase66','--phase67')")]
for old,new in frames:assert expected.count(old)==1;expected=expected.replace(old,new)
inverse=expected
for old,new in reversed(frames):assert inverse.count(new)==1;inverse=inverse.replace(new,old)
assert inverse.encode()==before and read(F/'inputs/run.py')==before
guarded(F/'inputs/run.py').write_text(expected)
# Fresh subprocess: never call the stale imported select_allocation after mutation.
green=subprocess.run(command,capture_output=True,env=env,timeout=90)
for c,b in [('stdout',green.stdout),('stderr',green.stderr)]:guarded(S/('green.'+c+'.txt')).write_bytes(b)
assert green.returncode==0 and b'Ran 6 tests' in green.stderr and b'OK' in green.stderr
assert read(target)==body and read(F/'inputs/run.py')==expected.encode()
for n,b in originals.items():assert read(F/'inputs'/n)==b
for n in ['phase67_continuation.py','test_allocation_phase67.py']:assert read(F/'inputs'/n)==read(S/n)
guarded(S/'run-after.py').write_text(expected)
report=dict(format='core038.allocation-phase67-admission.v1',allocation='inputs/allocation-phase67.json',engineering_cap_seconds=504000,only_extension_seconds=7200,original_goal_clock_boot_repair_preserved=True,all_physical_and_per_run_limits_unchanged=True,actual_missing_selector_red=True,control_tests=6,selector_frame_exact=True,source_capture=str(S),before_sha256=sha(before),after_sha256=sha(expected.encode()),preflight=dict(usage=u,free=f,projection=growth),scope='Only cumulative eligibility extends; full production goal, original clocks and selected amendment009 physical/perrun bounds stay unchanged. Actual six-control missing-selector red precedes exact3frames; fresh green subprocess avoids stale in-process imported selectors. No clock/budget reset.',whole_product_complete=False)
public=guarded(E/'allocation-phase67-admission001.json');public.write_text(json.dumps(report,indent=2)+'\n');sync_retained([S/'run-after.py',S/'red.stdout.txt',S/'red.stderr.txt',S/'green.stdout.txt',S/'green.stderr.txt',target,F/'inputs/run.py',public],[S,E,F/'inputs']);print(json.dumps(report))
