"""Losslessly retain the closed current QA receipt; every original status remains unchanged."""
import gzip,hashlib,json,os,resource,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from phase_profile_logic import require_closed
from retention_io068 import sync_retained
resource.setrlimit(resource.RLIMIT_CPU,(60,60));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase53'))
sha=lambda raw:hashlib.sha256(raw).hexdigest()
stage=guarded(P/'closed-qa-receipts078001');stage.mkdir(mode=0o700)
captured=guarded(stage/'controller.py');captured.write_bytes(read(Path(__file__)));sync_retained([captured],[stage,stage.parent])
rows=[]
for run in ['canonical-056']:
 path=guarded(E/run/'receipt.json')
 raw=read(path);assert sha(raw)==json.loads(read(E/'current-native-quality-021.json'))['receipt_sha256'];r=json.loads(raw);s=path.lstat();after=read(E/(run+'-source-after.json'))
 assert r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and json.loads(after)['source_unchanged']
 assert stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and s.st_size<=1024**2
 for stream in ['stdout','stderr']:assert sha(read(E/run/(stream+'.txt')))==r[stream+'_sha256']
 target=guarded(path.with_suffix('.json.gz'));assert not target.exists()
 encoded=gzip.compress(raw,compresslevel=1,mtime=0);assert gzip.decompress(encoded)==raw
 rows.append(dict(run=run,path=str(path.relative_to(E)),bytes=len(raw),sha256=sha(raw),gzip_bytes=len(encoded),gzip_sha256=sha(encoded),source_after_sha256=sha(after),exit_code=r['exit_code'],stop_reason=r['stop_reason'],mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns,inode=s.st_ino,device=s.st_dev))
assert len(rows)==1 and sum(row['bytes'] for row in rows)<=8*1024**2
plan=dict(format='core038.closed-qa-receipts-preservation076.v1',rows=rows,controller_sha256=sha(read(Path(__file__))),kept_raw='The current quality021 input list and current benchmark/guard evidence remain raw. Restore canonical056 receipt.json before its raw-only consumers; current canonical success meaning is unchanged.',restoration='Before historical raw-only consumers restore each whole standard receipt.json.gz to receipt.json, verify full bytes/hash/mode/uid/gid/timestamps. Complete exact raw originals also remain privately. Every original success or failure remains exactly its recorded outcome; no new validation acceptance follows.',validation_acceptance=False,whole_product_complete=False)
private_plan=guarded(stage/'plan.json');private_plan.write_text(json.dumps(plan,indent=2)+'\n')
public_plan=guarded(E/'closed-qa-receipts078-plan.json')
with public_plan.open('xb') as out:out.write(read(private_plan))
retained=[]
for row in rows:
 path=guarded(E/row['path']);raw=read(path);assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
 target=guarded(path.with_suffix('.json.gz'));backup=guarded(stage/(row['run']+'.json'));encoded=gzip.compress(raw,compresslevel=1,mtime=0)
 v=os.statvfs(E);assert v.f_bavail*v.f_frsize-len(encoded)-65536>=4009754624
 for dest,data in [(backup,raw),(target,encoded)]:
  with dest.open('xb') as out:out.write(data);out.flush();os.fsync(out.fileno())
 assert read(backup)==gzip.decompress(read(target))==raw
 retained.extend([backup,target])
sync_retained([captured,Path(__file__),private_plan,public_plan,*retained],[stage,stage.parent,E,F/'inputs',*[E/row['run'] for row in rows]])
for row in rows:
 path=guarded(E/row['path']);s=path.lstat();assert (s.st_ino,s.st_dev,s.st_nlink,stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid,s.st_mtime_ns,s.st_size)==(row['inode'],row['device'],1,row['mode'],row['uid'],row['gid'],row['mtime_ns'],row['bytes'])
 assert read(stage/(row['run']+'.json'))==gzip.decompress(read(path.with_suffix('.json.gz')))==read(path)
 path.unlink()
sync_retained([],[E/row['run'] for row in rows])
result=dict(format=plan['format'],files=len(rows),all_original_bytes_preserved=True,net_raw_bytes_reclaimed=sum(row['bytes']-row['gzip_bytes'] for row in rows),statuses=[dict(run=row['run'],exit_code=row['exit_code'],stop_reason=row['stop_reason']) for row in rows],validation_acceptance=False,whole_product_complete=False)
out=guarded(E/'closed-qa-receipts078-result.json')
with out.open('x') as stream:stream.write(json.dumps(result,indent=2)+'\n')
sync_retained([out],[E]);print(json.dumps(result))
