"""Capture before setup; genuine missing publisher red and bounded fresh controls."""
import hashlib,json,os,resource,subprocess,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039');S=P/'publication090-controls001'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from retention_io068 import sync_retained
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
 mode=sys.argv[1];assert mode in ['red','green'];assert not guarded(P/'active-tree.json').exists()
 if mode=='red':
  guarded(S).mkdir(mode=0o700,exist_ok=False)
  for name in ['publication_controls090.py','test_publication090.py']:guarded(S/name).write_bytes(read(F/'inputs'/name))
  guarded(S/'source-before.json').write_text(json.dumps({n:sha(read(S/n)) for n in ['publication_controls090.py','test_publication090.py']})+'\n')
  sync_retained([S/'publication_controls090.py',S/'test_publication090.py',S/'source-before.json'],[S])
  assert not guarded(F/'inputs/publication090.py').exists()
 for name in ['publication_controls090.py','test_publication090.py']:assert read(F/'inputs'/name)==read(S/name)
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 for kind,bound in [(resource.RLIMIT_AS,1024**3),(resource.RLIMIT_CPU,120),(resource.RLIMIT_CORE,0),(resource.RLIMIT_FSIZE,1024**2)]:resource.setrlimit(kind,(bound,bound))
 a=select_allocation(F,'phase62');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,)
 u,f=observe(g);growth=dict(cache_growth=1024**2,temporary_growth=65536,evidence_growth=16384,data_growth=16384);admit(g.limits,u,f,**growth)
 if mode=='green':
  for n in ['publication090.py','git_tree_budget090.py']:guarded(S/n).write_bytes(read(F/'inputs'/n))
 env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONPATH':str(R/'experiments/kernel037')+os.pathsep+str(F/'inputs')}
 command=[sys.executable,'-B',str(F/'inputs/test_publication090.py')]
 child=subprocess.run(command,env=env,capture_output=True,timeout=60)
 for n,b in [('stdout',child.stdout),('stderr',child.stderr)]:
  assert len(b)<=65536;guarded(S/(mode+'.'+n+'.txt')).write_bytes(b)
 guarded(S/(mode+'.json')).write_text(json.dumps(dict(command=command,exit_code=child.returncode,usage=u,free=f,projection=growth,scope='Eight focused publisher controls only; no whole orchestration/source/product qualification.'))+'\n')
 if mode=='red':assert child.returncode==1 and b"No module named 'publication090'" in child.stderr
 else:assert child.returncode==0 and b'Ran 8 tests' in child.stderr and b'OK' in child.stderr
 sync_retained([S/(mode+'.json'),S/(mode+'.stdout.txt'),S/(mode+'.stderr.txt')],[S]);print(mode,child.returncode)
if __name__=='__main__':main()
