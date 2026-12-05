"""Finish phase62 after retained frame mismatch, preserving existing bytes/clocks."""
import sys,json,hashlib,os,resource,subprocess
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');S=P/'allocation-phase62-source002';B=P/'allocation-phase62-source001'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from retention_io068 import sync_retained
sha=lambda b:hashlib.sha256(b).hexdigest()
assert not guarded(P/'active-tree.json').exists();guarded(S).mkdir(mode=0o700,exist_ok=False)
source=read(Path(__file__));guarded(S/'controller.py').write_bytes(source);before=read(B/'run-before.py');guarded(S/'run-before.py').write_bytes(before)
assert read(F/'inputs/phase62_continuation.py')==read(B/'controller.py') and read(F/'inputs/run.py')==before
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_CPU,(120,120));resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3))
prior_path=select_allocation(F,'phase61');allocation_check(prior_path);prior=json.loads(read(prior_path));expected=dict(prior,format='core038.allocation.phase62.v1',engineering_cap_seconds=prior['engineering_cap_seconds']+7200,predecessor=dict(path='inputs/allocation-phase61.json',sha256=sha(read(prior_path))))
assert read(F/'inputs/allocation-phase62.json')==(json.dumps(expected,indent=2)+'\n').encode()
profile,digest=select_profile(F,'data-reserve3824');gate=GateRunner37(profile_path=profile,expected_sha=digest,allocation_path=prior_path);gate.control_paths=(F,);usage,free=observe(gate);growth=dict(cache_growth=1024**2,temporary_growth=128*1024,evidence_growth=32*1024,data_growth=32*1024);admit(gate.limits,usage,free,**growth)
guarded(S/'preflight.json').write_text(json.dumps(dict(usage=usage,free=free,projection=growth))+'\n')
after=before.decode()
for old,new in [("'phase60','phase61')","'phase60','phase61','phase62')"),("'phase61':'phase60'}","'phase61':'phase60','phase62':'phase61'}"),("'--phase60','--phase61')","'--phase60','--phase61','--phase62')")]:
 assert after.count(old)==1;after=after.replace(old,new)
guarded(F/'inputs/run.py').write_text(after)
r=subprocess.run([sys.executable,'-B',str(F/'inputs/test_allocation_phase62.py')],capture_output=True,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),timeout=90)
for name,raw in [('green.stdout.txt',r.stdout),('green.stderr.txt',r.stderr)]:guarded(S/name).write_bytes(raw)
assert r.returncode==0 and b'Ran 6 tests' in r.stderr and b'OK' in r.stderr
allocation_check(select_allocation(F,'phase62'));assert read(F/'inputs/run.py')==after.encode();guarded(S/'run-after.py').write_text(after)
report=dict(format='core038.allocation-phase62-admission.v1',allocation='inputs/allocation-phase62.json',engineering_cap_seconds=468000,only_extension_seconds=7200,original_goal_clock_boot_repair_preserved=True,all_physical_and_per_run_limits_unchanged=True,actual_missing_selector_red=True,control_tests=6,selector_frame_exact=True,source_capture=str(S),failed_preparation=str(B),scope='Initial green controller rejected old selector frames before any selector write. New controller reuses exact allocation JSON and prior red, fixes only3selectorframes; no reset/budget recreation.',whole_product_complete=False)
guarded(E/'allocation-phase62-admission001.json').write_text(json.dumps(report,indent=2)+'\n');sync_retained([S/'controller.py',S/'preflight.json',S/'run-before.py',S/'run-after.py',S/'green.stdout.txt',S/'green.stderr.txt',E/'allocation-phase62-admission001.json'],[S,E]);print(json.dumps(report))
