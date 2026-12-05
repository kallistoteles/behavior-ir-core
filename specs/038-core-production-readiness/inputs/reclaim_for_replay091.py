"""Capture before selection; reuse closed-test preservation policy for proof-tool headroom."""
import json,os,re,resource,stat,subprocess,sys
from pathlib import Path
R=Path('/data/repos/behavior-ir-core-033');F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039');S=P/'closed-canonical091-selection003'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import observe
from retention_io068 import sync_retained
def main():
 assert not guarded(P/'active-tree.json').exists();guarded(S).mkdir(mode=0o700,exist_ok=False)
 guarded(S/'controller-before.py').write_bytes(read(Path(__file__)));sync_retained([S/'controller-before.py'],[S])
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});resource.setrlimit(resource.RLIMIT_AS,(8*1024**3,)*2);resource.setrlimit(resource.RLIMIT_CPU,(1200,1200))
 m=json.loads(read(F/'evidence/source-inputs-954a9ad44d75c3180537fd21bbaf87e19d288bbb124211099f50da94affaa1ec.json'));allowed={Path(r['path']).stem.replace('-','_') for r in m if re.fullmatch(r'crates/[^/]+/tests/[^/]+\.rs',r['path'])}
 candidates=[]
 with os.scandir(guarded(P/'target/debug/deps')) as entries:
  for entry in entries:
   if entry.name in {'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'}:continue
   match=re.fullmatch(r'([A-Za-z0-9_]+)-([0-9a-f]{16})',entry.name)
   if not match or match[1] not in allowed:continue
   info=entry.stat(follow_symlinks=False)
   if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_nlink!=1:continue
   with guarded(Path(entry.path)).open('rb') as source:magic=source.read(4)
   if magic==b'\x7fELF':candidates.append(dict(name=entry.name,bytes=info.st_size))
 candidates.sort(key=lambda r:r['bytes'],reverse=True);guarded(S/'candidates-before.json').write_text(json.dumps(candidates,indent=2)+'\n')
 old=P/'closed-canonical090-retention001';original=read(old/'repair.py').decode();reports=[]
 for index in range(8,13):
  a=select_allocation(F,'phase63');allocation_check(a);p,d=select_profile(F,'data-reserve3824');g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=a);g.control_paths=(F,);u,f=observe(g)
  if g.limits['cache_bytes']-u['cache']>=96*1024**2:break
  chosen=[];total=0
  for row in candidates:
   if row.get('selected'):continue
   if total+row['bytes']<=60*1024**2:chosen.append(row);total+=row['bytes']
  assert chosen and total<=60*1024**2
  for row in chosen:row['selected']=index
  label='closed-canonical091-retention'+str(index).zfill(3);stage=guarded(P/'tmp'/label);stage.mkdir(mode=0o700,exist_ok=False)
  for n in ['cache_policy.py','test_cache_policy.py','red.stderr.txt','green.stderr.txt']:guarded(stage/n).write_bytes(read(old/n))
  code=original.replace('closed-canonical090-retention001',label).replace("'phase62'","'phase63'");left=code.index(' targets=[(old/name,');right=code.index('\n rows=[]',left)
  code=code[:left]+" targets=[(old/name,E/'canonical-060/receipt.json','elf') for name in "+repr([r['name'] for r in chosen])+']'+code[right:]
  code=code.replace('core038.closed-canonical090-retention001.v1','core038.'+label+'.v1')
  code=code.replace('from cache_policy import admit_cache_repair','from cache_policy import admit_cache_repair\nfrom ir_stream084 import CountedWriter')
  code=code.replace('temporary_growth=64*1024**2','temporary_growth=32*1024**2+65536').replace('promoted_cache_bytes=64*1024**2+65536','promoted_cache_bytes=32*1024**2+65536')
  code=code.replace("fileobj=destination,mode='wb'", "fileobj=CountedWriter(destination,32*1024**2-retained),mode='wb'").replace('assert retained<=64*1024**2','assert retained<=32*1024**2')
  guarded(stage/'repair.py').write_text(code)
  result=subprocess.run([sys.executable,'-B',str(stage/'repair.py')],capture_output=True,timeout=240,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'))
  guarded(S/(str(index)+'-stdout.txt')).write_bytes(result.stdout);guarded(S/(str(index)+'-stderr.txt')).write_bytes(result.stderr);assert result.returncode==0,result.stderr.decode()
  reports.append(dict(stage=label,files=len(chosen),raw_bytes=total,result=json.loads(read(P/label/'result.json'))));guarded(S/'completed-batches.json').write_text(json.dumps(reports,indent=2)+'\n');print(json.dumps(dict(batch=index,files=len(chosen),raw_bytes=total)),flush=True)
 else:raise ValueError('ReplayHeadroomNotReached')
 assert read(Path(__file__))==read(S/'controller-before.py');print(json.dumps(dict(batches=len(reports),cache_headroom_bytes=g.limits['cache_bytes']-u['cache'],target_headroom_bytes=96*1024**2,all_bytes_retained=True)))
if __name__=='__main__':main()
