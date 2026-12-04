"""Preserve complete closed unsuccessful QA receipts as standard gzip, without status promotion."""
import gzip,hashlib,json,os,resource,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from retention_io068 import sync_retained
resource.setrlimit(resource.RLIMIT_CPU,(60,60));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
assert not guarded(P/'active-tree.json').exists()
sha=lambda b:hashlib.sha256(b).hexdigest()
stage=guarded(P/'closed-failed-qa-receipts075001');assert not stage.exists()
rows=[]
for run in ['canonical-047','canonical-048','canonical-049','canonical-050']:
 path=guarded(E/run/'receipt.json');raw=read(path);r=json.loads(raw);s=path.lstat();after=read(E/(run+'-source-after.json'))
 assert r['exit_code']==-9 and r['stop_reason']=='CacheGrowthLimit' and r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and json.loads(after)['source_unchanged']
 assert stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1
 for stream in ['stdout','stderr']:assert sha(read(E/run/(stream+'.txt')))==r[stream+'_sha256']
 encoded=gzip.compress(raw,compresslevel=1,mtime=0);assert gzip.decompress(encoded)==raw
 rows.append(dict(run=run,path=str(path.relative_to(E)),bytes=len(raw),sha256=sha(raw),gzip_bytes=len(encoded),gzip_sha256=sha(encoded),source_after_sha256=sha(after),exit_code=r['exit_code'],stop_reason=r['stop_reason'],mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns,inode=s.st_ino,device=s.st_dev))
stage.mkdir(mode=0o700)
plan=dict(format='core038.closed-failed-qa-receipts-preservation075.v1',rows=rows,controller_sha256=sha(read(Path(__file__))),restoration='Before historical raw-only consumers restore the complete receipt.json.gz to receipt.json, verify full bytes/hash and recorded metadata. Exact raw originals also remain privately. Every original failure remains failed; no quality acceptance is inferred.',validation_acceptance=False)
plan_path=stage/'plan.json';plan_path.write_text(json.dumps(plan,indent=2)+'\n');(stage/'controller.py').write_bytes(read(Path(__file__)))
for row in rows:
 path=guarded(E/row['path']);raw=read(path);assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
 target=path.with_suffix('.json.gz');backup=stage/(row['run']+'.json');encoded=gzip.compress(raw,compresslevel=1,mtime=0)
 v=os.statvfs(E);assert v.f_bavail*v.f_frsize-len(encoded)-65536>=4009754624
 for dest,data in [(backup,raw),(target,encoded)]:
  with guarded(dest).open('xb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
 sync_retained([backup,target,plan_path,stage/'controller.py'],[stage,stage.parent,path.parent])
 assert read(backup)==gzip.decompress(read(target))==read(path)
 s=path.lstat();assert (s.st_ino,s.st_dev,s.st_nlink)==(row['inode'],row['device'],1)
 path.unlink();sync_retained([],[path.parent])
result=dict(plan,all_original_bytes_preserved=True,net_raw_bytes_reclaimed=sum(r['bytes']-r['gzip_bytes'] for r in rows))
out=E/'closed-failed-qa-receipts-075.json';out.write_text(json.dumps(result,indent=2)+'\n');sync_retained([out],[E])
print(json.dumps(dict(files=len(rows),net_raw_bytes_reclaimed=result['net_raw_bytes_reclaimed'],validation_acceptance=False)))
