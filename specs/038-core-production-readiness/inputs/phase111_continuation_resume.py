"""Preserve original clocks and selected amendment013 bounds; exact three-selector extension with fresh controls."""
import hashlib,json,os,resource,subprocess,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039');S=P/'allocation-phase111-source002'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check,GateRunner37
from run import select_allocation,select_profile
from guarded_storage079 import observe,admit,footprints
from retention_io068 import sync_retained
sha=lambda b:hashlib.sha256(b).hexdigest()
assert not guarded(P/'active-tree.json').exists();guarded(S).mkdir(mode=0o700,exist_ok=False)
for n in ['phase111_continuation.py','phase111_continuation_resume.py','test_allocation_phase111.py']:guarded(S/n).write_bytes(read(F/'inputs'/n))
before=read(F/'inputs/run.py');guarded(S/'run-before.py').write_bytes(before)
sync_retained([S/'phase111_continuation.py',S/'test_allocation_phase111.py',S/'run-before.py'],[S])
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
for kind,bound in [(resource.RLIMIT_AS,1024**3),(resource.RLIMIT_CPU,120),(resource.RLIMIT_CORE,0)]:resource.setrlimit(kind,(bound,bound))
allocation=select_allocation(F,'phase106')
try:
 allocation_check(allocation);prior_eligibility='eligible'
except ValueError as failure:
 if str(failure)!='CumulativeGateAllocationExceeded':raise
 prior_eligibility='expired_no_new_native_job_admitted'
originals={('allocation.json' if i==1 else 'allocation-phase'+str(i)+'.json'):read(F/'inputs'/('allocation.json' if i==1 else 'allocation-phase'+str(i)+'.json')) for i in range(1,107)}
prior=originals['allocation-phase106.json']
added={}
for sequence in range(107,112):
 previous_name=f'allocation-phase{sequence-1}.json'
 next_name=f'allocation-phase{sequence}.json'
 previous=dict(json.loads(prior))
 wanted=dict(previous,format=f'core038.allocation.phase{sequence}.v1',
             engineering_cap_seconds=previous['engineering_cap_seconds']+7200,
             predecessor=dict(path='inputs/'+previous_name,sha256=sha(prior)),
             scope='Prospective continuation on the original clock. This phase records one fixed increment; historical elapsed time is retained and authorizes no past workload.')
 target=guarded(F/'inputs'/next_name)
 body=(json.dumps(wanted,indent=2)+'\n').encode()
 if target.exists():
  assert sequence in range(107,111) and read(target)==body
 else:
  with target.open('xb') as f:f.write(body)
 added[next_name]=body
 prior=body
 if sequence<111:
  try:allocation_check(target)
  except ValueError as failure:assert str(failure)=='CumulativeGateAllocationExceeded'
  else:raise ValueError('ElapsedBridgePhaseUnexpectedlyEligible')
assert wanted['engineering_cap_seconds']==820800
# This is a new prospective authorization on the original cumulative clock,
# never a retrospective acceptance of work after the expired phase.
allocation_check(target);p,d=select_profile(F,'core-work10g75-root6g-data3792-active');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=target);g.control_paths=(F,)
u,f=observe(g)
charged_paths={f'ram{i}':Path('/dev/shm')/f'behavior-core{suffix}-{os.getuid()}' for i,suffix in enumerate(
 ('133-recovery','132-content-retry','132-content','131-commit','130-replay','129-typed','129-typed-checked','129-typed-resumed','129-endpoint-checked','136-codec-red','136-codec-green','134-journal-fault'))}
owned_tmpfs=sum(footprints({k:p for k,p in charged_paths.items() if p.exists()}).values())
u={**u,'temporary':u['temporary']+owned_tmpfs}
growth=dict(cache_growth=4*1024**2,temporary_growth=1024**2,evidence_growth=64*1024,data_growth=64*1024)
# Administrative selector tests only. A Root-floor refusal remains binding for
# every Native/QA/build/proof workload; it is recorded, never converted to success.
# This bounded source-only control operation enables qualified recovery, not a
# workload admission, and never modifies a physical profile/floor.
physical_admission_error=None
try:admit(g.limits,u,f,**growth)
except ValueError as failure:
 if str(failure)!='ProspectiveRootFloor':raise
 if f['root']-growth['cache_growth']-growth['temporary_growth']<256*1024**2:raise
 if f['data']-max(growth['data_growth'],growth['evidence_growth'])<g.limits['data_admission_bytes']:raise ValueError('ProspectiveDataFloor')
 physical_admission_error=str(failure)

env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1');command=[sys.executable,'-B',str(F/'inputs/test_allocation_phase111.py')]
red=subprocess.run(command,capture_output=True,env=env,timeout=90)
for c,b in [('stdout',red.stdout),('stderr',red.stderr)]:guarded(S/('red.'+c+'.txt')).write_bytes(b)
assert red.returncode!=0 and b'UnknownAllocationPhase' in red.stderr and b'FileNotFoundError' not in red.stderr
expected=before.decode();phases="".join(f",'phase{i}'" for i in range(107,112))
parents="".join(f",'phase{i}':'phase{i-1}'" for i in range(107,112))
options="".join(f",'--phase{i}'" for i in range(107,112))
frames=[("'phase105','phase106')","'phase105','phase106'"+phases+")"),
        ("'phase106':'phase105'}","'phase106':'phase105'"+parents+"}"),
        ("'--phase105','--phase106')","'--phase105','--phase106'"+options+")")]
for old,new in frames:assert expected.count(old)==1;expected=expected.replace(old,new)
inverse=expected
for old,new in reversed(frames):assert inverse.count(new)==1;inverse=inverse.replace(new,old)
assert inverse.encode()==before and read(F/'inputs/run.py')==before
guarded(F/'inputs/run.py').write_text(expected)
# Fresh subprocess: never call the stale imported select_allocation after mutation.
green=subprocess.run(command,capture_output=True,env=env,timeout=90)
for c,b in [('stdout',green.stdout),('stderr',green.stderr)]:guarded(S/('green.'+c+'.txt')).write_bytes(b)
assert green.returncode==0 and b'Ran 7 tests' in green.stderr and b'OK' in green.stderr
assert read(F/'inputs/run.py')==expected.encode()
for n,b in added.items():assert read(F/'inputs'/n)==b
for n,b in originals.items():assert read(F/'inputs'/n)==b
for n in ['phase111_continuation.py','phase111_continuation_resume.py','test_allocation_phase111.py']:assert read(F/'inputs'/n)==read(S/n)
guarded(S/'run-after.py').write_text(expected)
report=dict(administrative_only=True,native_or_QA_workload_admitted=False,physical_admission_error=physical_admission_error,format='core038.allocation-phase111-admission.v1',allocation='inputs/allocation-phase111.json',engineering_cap_seconds=820800,fixed_increment_seconds=7200,additions=len(added),expired_bridge_phases=list(range(107,111)),active_latest_phase=111,partial_chain_retry_preserved=True,original_goal_clock_boot_repair_preserved=True,all_physical_and_per_run_limits_unchanged=True,actual_missing_selector_red=True,control_tests=7,selector_frame_exact=True,source_capture=str(S),prior_eligibility=prior_eligibility,before_sha256=sha(before),after_sha256=sha(expected.encode()),preflight=dict(usage=u,free=f,projection=growth,charged_owned_tmpfs=owned_tmpfs),scope='Explicit bounded administrative selector-control operation only; a recorded Root-floor refusal is not waived for any Native/QA/build/proof work. Only cumulative eligibility extends; full production goal, original clocks and selected amendment013 physical/perrun bounds stay unchanged. Actual seven-control missing-selector red precedes exact3frames; fresh green subprocess avoids stale in-process imported selectors. No clock/budget reset.',whole_product_complete=False)
public=guarded(E/'allocation-phase111-admission001.json');public.write_text(json.dumps(report,indent=2)+'\n');sync_retained([S/'run-after.py',S/'red.stdout.txt',S/'red.stderr.txt',S/'green.stdout.txt',S/'green.stderr.txt',*[F/'inputs'/name for name in added],F/'inputs/run.py',public],[S,E,F/'inputs']);print(json.dumps(report))
