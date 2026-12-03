"""Move four complete closed compiler archives out of the temporary role."""
import hashlib,json,os,resource,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from retention_io068 import sync_retained
resource.setrlimit(resource.RLIMIT_CPU,(60,60));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2))
assert not guarded(P/'active-tree.json').exists()
sha=lambda raw:hashlib.sha256(raw).hexdigest()
stage=guarded(P/'normalization-compiled-relocation069001');stage.mkdir(mode=0o700,exist_ok=False)
guarded(stage/'controller.py').write_bytes(read(Path(__file__)))
rows=[]
for name in ['normalization069proof001','normalization069proof002','normalization069benign001','normalization069benign002']:
 planPath=guarded(P/'tmp'/(name+'-compiled-retention/plan.json'));planRaw=read(planPath);plan=json.loads(planRaw)
 receipt=json.loads(read(F/'evidence'/plan['run']/'receipt.json'));after=json.loads(read(F/'evidence'/(plan['run']+'-source-after.json')))
 assert receipt['tree_empty'] and receipt['group_empty'] and not receipt['leftovers_killed'] and after['source_unchanged']
 assert (receipt['exit_code'],receipt['stop_reason']) in [(0,None),(-9,'CacheGrowthLimit'),(-9,'TemporaryGrowthLimit')]
 source=guarded(Path(plan['compiled_archive']));info=source.lstat()
 assert stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid() and info.st_nlink==1
 raw=read(source);assert (len(raw),sha(raw))==(plan['compiled_archive_bytes'],plan['compiled_archive_sha256'])
 target=guarded(stage/(name+'.tar.gz'));os.link(source,target);assert read(target)==raw
 rows.append(dict(original_path=str(source),retained_path=str(target),bytes=len(raw),sha256=sha(raw),source_plan=str(planPath),source_plan_sha256=sha(planRaw),inode=info.st_ino,device=info.st_dev,mode=stat.S_IMODE(info.st_mode),uid=info.st_uid,gid=info.st_gid,atime_ns=info.st_atime_ns,mtime_ns=info.st_mtime_ns))
ledger=dict(format='core038.closed-compiled-relocation069.v1',files=rows,original_bytes_preserved=True,validation_acceptance=False,restoration='Restore each original compiler-archive path from the retained exact inode/bytes, checking SHA/mode/owner/timestamps, before historical raw-only consumers; then use its unchanged complete tar ledger to restore compiled modules. Compiler caches confer no application proof acceptance; both original failures stay failures.')
ledgerPath=guarded(stage/'plan.json');ledgerPath.write_text(json.dumps(ledger,indent=2)+'\n')
public=guarded(F/'evidence/normalization-compiled-relocation069001.json');public.write_bytes(read(ledgerPath))
sync_retained([stage/'controller.py',ledgerPath,public,*[row['retained_path'] for row in rows]],[stage,stage.parent,public.parent])
for row in rows:
 source=guarded(Path(row['original_path']));target=guarded(Path(row['retained_path']))
 assert source.lstat().st_ino==target.lstat().st_ino==row['inode'] and source.lstat().st_nlink==2
 assert sha(read(target))==sha(read(source))==row['sha256'];source.unlink()
 fd=os.open(source.parent,os.O_DIRECTORY)
 try:os.fsync(fd)
 finally:os.close(fd)
print(json.dumps(dict(files=len(rows),temporary_bytes_reclaimed=sum(row['bytes'] for row in rows),same_complete_original_inodes=True,validation_acceptance=False)))
