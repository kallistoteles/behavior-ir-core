from pathlib import Path
import hashlib
import json
import os
import resource
import signal
import subprocess
import sys

w=Path(__file__).absolute().parent
p=w.parents[4]
assert p.name=='w039' and not (p/'active-tree.json').exists()
repo=Path('/data/repos/behavior-ir-core-033')
spec=repo/'specs/038-core-production-readiness'
sys.path[:0]=[str(repo/'experiments/kernel037'),str(spec/'inputs')]
from run import select_allocation, select_profile
from runner import GateRunner37
from guarded_storage079 import observe, admit
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
resource.setrlimit(resource.RLIMIT_AS,(8*1024**3,8*1024**3))
resource.setrlimit(resource.RLIMIT_CPU,(90,90))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
allocation=select_allocation(spec,'phase82')
profile,digest=select_profile(spec,'core-work10g75-root6g-data3792-active')
g=GateRunner37(profile_path=profile,expected_sha=digest,allocation_path=allocation)
usage,free=observe(g)
growth=dict(cache_growth=0,temporary_growth=8*1024**2,evidence_growth=0,data_growth=0)
admit(g.limits,usage,free,**growth)

plan=json.loads((p/'native-stdlib105-admission003/plan.json').read_bytes())
sdk=Path(plan['sdk'])
lean=sdk/'bin/lean'
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(lean)==plan['lean']['sha256']
compiled=w/'compiled'
project=w/'project'
env=dict(os.environ, **plan['environment'])
env['LEAN_PATH']=os.pathsep.join([str(compiled),str(p/'tmp/decimal-decoder122-proof/compiled'),str(p/'tmp/decimal-payload119-replay/compiled'),str(p/'tmp/decimal-gate118-replay/compiled'),str(w.parent/'legacy115-bound/compiled'),str(w.parent/'proof-bound/compiled'),plan['environment']['LEAN_PATH']])
env['PATH']=str(sdk/'bin')
env['TMPDIR']=str(w)
def limits():
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    for lim,num in [(resource.RLIMIT_AS,8*1024**3),(resource.RLIMIT_CPU,40),
                    (resource.RLIMIT_FSIZE,2*1024**2),(resource.RLIMIT_CORE,0)]:
        resource.setrlimit(lim,(num,num))
module=sys.argv[1]
src=project/(module+'.lean')
ident=str(module).replace('/','-')
name=sys.argv[2]
assert name.isalnum()
args=[str(lean),'-DwarningAsError=true','-j1','-s131072','-M4096','-R',str(project),'-o',str(compiled/(module+'.olean')),str(src)]
original=sha(src)
out=w/(ident+'-'+name+'.stdout')
err=w/(ident+'-'+name+'.stderr')
with out.open('xb') as stdout, err.open('xb') as stderr:
    proc=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,cwd=project,env=env,preexec_fn=limits,start_new_session=True)
    timeout=False
    try:
        code=proc.wait(timeout=45)
    except subprocess.TimeoutExpired:
        timeout=True
        os.killpg(proc.pid,signal.SIGKILL)
        code=proc.wait()
try:
    os.killpg(proc.pid,0)
except ProcessLookupError:
    closed=True
else:
    os.killpg(proc.pid,signal.SIGKILL)
    closed=False
assert sha(src)==original and closed
(w/(ident+'-'+name+'.json')).write_text(json.dumps(dict(argv=args,source_sha256=original,exit_code=code,timeout=timeout,group_empty=closed,stdout_sha256=sha(out),stderr_sha256=sha(err)),indent=2)+'\n')
print(out.read_text()[-8000:],err.read_text()[-2000:])
sys.exit(code)
