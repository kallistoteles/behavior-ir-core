"""Fresh-process final verification after retaining both failed setup controllers."""
import sys,json,hashlib,os,resource,subprocess
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');S=P/'allocation-phase62-source003';B=P/'allocation-phase62-source001'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from retention_io068 import sync_retained
sha=lambda b:hashlib.sha256(b).hexdigest()
assert not guarded(P/'active-tree.json').exists();guarded(S).mkdir(mode=0o700,exist_ok=False)
guarded(S/'controller.py').write_bytes(read(Path(__file__)));before=read(B/'run-before.py');expected=before.decode()
for old,new in [("'phase60','phase61')","'phase60','phase61','phase62')"),("'phase61':'phase60'}","'phase61':'phase60','phase62':'phase61'}"),("'--phase60','--phase61')","'--phase60','--phase61','--phase62')")]:
 assert expected.count(old)==1;expected=expected.replace(old,new)
assert read(F/'inputs/run.py')==expected.encode()
prior=json.loads(read(F/'inputs/allocation-phase61.json'));wanted=dict(prior,format='core038.allocation.phase62.v1',engineering_cap_seconds=prior['engineering_cap_seconds']+7200,predecessor=dict(path='inputs/allocation-phase61.json',sha256=sha(read(F/'inputs/allocation-phase61.json'))))
assert read(F/'inputs/allocation-phase62.json')==(json.dumps(wanted,indent=2)+'\n').encode()
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_CPU,(120,120));resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3))
allocation_check(select_allocation(F,'phase62'))
r=subprocess.run([sys.executable,'-B',str(F/'inputs/test_allocation_phase62.py')],capture_output=True,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'),timeout=90)
for name,raw in [('green.stdout.txt',r.stdout),('green.stderr.txt',r.stderr)]:guarded(S/name).write_bytes(raw)
assert r.returncode==0 and b'Ran 6 tests' in r.stderr and b'OK' in r.stderr
report=dict(format='core038.allocation-phase62-admission.v1',allocation='inputs/allocation-phase62.json',engineering_cap_seconds=468000,only_extension_seconds=7200,original_goal_clock_boot_repair_preserved=True,all_physical_and_per_run_limits_unchanged=True,actual_missing_selector_red=True,control_tests=6,selector_frame_exact=True,source_capture=str(S),prior_captures=[str(B),str(P/'allocation-phase62-source002')],scope='Initial controller rejects old selector frames before any selector write. Second applies exact3frames and passes6freshprocess tests, then its already-imported old selector rejects phase62 in memory. This freshprocess verifies exactexistingselector/allocationbytes, rechecks6controls and does not rewrite either. No budget or clock reset.',before_sha256=sha(before),after_sha256=sha(expected.encode()),whole_product_complete=False)
guarded(S/'run-after.py').write_text(expected);guarded(E/'allocation-phase62-admission001.json').write_text(json.dumps(report,indent=2)+'\n');sync_retained([S/'controller.py',S/'run-after.py',S/'green.stdout.txt',S/'green.stderr.txt',E/'allocation-phase62-admission001.json'],[S,E]);print(json.dumps(report))
