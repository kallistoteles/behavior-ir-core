"""Share only explicitly named closed recorder snapshots, with fresh identity/metadata checks."""
import gzip,hashlib,json,os,resource,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from phase_profile_logic import require_closed
from retention_io068 import sync_retained
sha=lambda raw:hashlib.sha256(raw).hexdigest()

def check_alias(row,links):
 path=guarded(Path(row['path']));s=path.lstat()
 assert stat.S_ISREG(s.st_mode)
 assert (s.st_dev,s.st_ino,s.st_nlink,stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid,s.st_mtime_ns)==(row['device'],row['inode'],links,row['mode'],row['uid'],row['gid'],row['mtime_ns'])
 assert (len(read(path)),sha(read(path)))==(row['bytes'],row['sha256'])
 return path

def main():
 resource.setrlimit(resource.RLIMIT_CPU,(120,120));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0));os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
 assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase52'))
 stage=guarded(P/'closed-recorder-snapshots077001');mode=sys.argv[1];assert mode in ['plan','apply']
 if mode=='plan':
  stage.mkdir(mode=0o700,exist_ok=False)
  cases=['smoke','n2-h8','n256-h8','n2-h128','n256-h128']
  runs=['borrowed076-'+kind+'-'+case for kind in ['cell','restart','compare'] for case in cases]+['borrowed076-public-check001','latency077-feedback001','latency077-trace001']
  reference=read(R/'experiments/transition-study036/recorder.py');rows=[]
  for run in runs:
   receipt_raw=read(E/run/'receipt.json');after_raw=read(E/(run+'-source-after.json'));r=json.loads(receipt_raw);a=json.loads(after_raw);require_closed(r,a,{0,1})
   path=guarded(E/run/'source-context/recorder.py');s=path.lstat()
   assert stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid()
   if s.st_nlink!=1:continue
   raw=read(path);assert raw==reference
   rows.append(dict(path=str(path),bytes=len(raw),sha256=sha(raw),device=s.st_dev,inode=s.st_ino,mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns,run=run,receipt_sha256=sha(receipt_raw),source_after_sha256=sha(after_raw),exit_code=r['exit_code']))
  assert len(rows)>=2 and len({(r['device'],r['mode'],r['uid'],r['gid']) for r in rows})==1
  plan=dict(format='core038.closed-recorder-snapshots077.v1',rows=rows,controller_sha256=sha(read(Path(__file__))),reference_sha256=sha(reference),scope='Only standalone recorder.py copies from the18 named terminal producers with empty groups/trees, no killed leftovers and unchanged sources. Complete bytes equal the existing immutable reviewed recorder source. Receipt success/failure states remain unchanged. Current agent exclusively owns these immutable closed snapshots; no concurrent writer is permitted.',restoration='All paths/full bytes/mode/uid/gid remain. Before mutation or independent inode/timestamp-sensitive consumers restore independent complete copies from payload.gz and recorded per-path metadata.',whole_product_complete=False)
  target=guarded(stage/'plan.json');target.write_text(json.dumps(plan,indent=2)+'\n');controller=guarded(stage/'controller.py');controller.write_bytes(read(Path(__file__)));sync_retained([target,controller],[stage,stage.parent]);print(json.dumps(dict(files=len(rows),data_bytes_reclaimable=(len(rows)-1)*len(reference))));return
 plan=json.loads(read(stage/'plan.json'));assert plan['controller_sha256']==sha(read(Path(__file__)))
 for row in plan['rows']:
  require_closed(json.loads(read(E/row['run']/'receipt.json')),json.loads(read(E/(row['run']+'-source-after.json'))),{0,1})
  assert sha(read(E/row['run']/'receipt.json'))==row['receipt_sha256'] and sha(read(E/(row['run']+'-source-after.json')))==row['source_after_sha256']
  check_alias(row,1)
 raw=read(Path(plan['rows'][0]['path']));payload=guarded(stage/'payload.gz');encoded=gzip.compress(raw,compresslevel=1,mtime=0)
 with payload.open('xb') as output:output.write(encoded)
 assert gzip.decompress(read(payload))==raw
 encoded_plan=gzip.compress(read(stage/'plan.json'),compresslevel=1,mtime=0);assert gzip.decompress(encoded_plan)==read(stage/'plan.json')
 v=os.statvfs(E);assert v.f_bavail*v.f_frsize-len(encoded_plan)-16384>=4009754624
 public=guarded(E/'closed-recorder-snapshots077-plan.json.gz')
 with public.open('xb') as output:output.write(encoded_plan)
 source=check_alias(plan['rows'][0],1)
 sync_retained([payload,stage/'plan.json',stage/'controller.py',Path(__file__),public,source],[stage,stage.parent,E,F/'inputs',source.parent])
 for offset,row in enumerate(plan['rows'][1:],1):
  check_alias(plan['rows'][0],offset);target=check_alias(row,1);temporary=guarded(target.with_name('recorder.py.share077'));assert not temporary.exists()
  os.link(source,temporary);os.replace(temporary,target)
  current=target.lstat();assert (current.st_dev,current.st_ino,current.st_nlink,stat.S_IMODE(current.st_mode),current.st_uid,current.st_gid)==(plan['rows'][0]['device'],plan['rows'][0]['inode'],offset+1,row['mode'],row['uid'],row['gid']) and read(target)==raw
 sync_retained([],[Path(r['path']).parent for r in plan['rows']]);result=dict(format=plan['format'],files=len(plan['rows']),all_paths_and_full_bytes_preserved=True,data_bytes_reclaimed=(len(plan['rows'])-1)*len(raw),producer_outcomes_unchanged=True,whole_product_complete=False)
 output=guarded(E/'closed-recorder-snapshots077-result.json');output.write_text(json.dumps(result,indent=2)+'\n');sync_retained([output],[E]);print(json.dumps(result))
if __name__=='__main__':main()
