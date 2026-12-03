"""Relocate complete closed owned gzip caches without copying their inodes."""
import hashlib,json,os,resource,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from retention_io068 import sync_retained
resource.setrlimit(resource.RLIMIT_CPU,(60,60));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2))
assert not guarded(P/'active-tree.json').exists()
old=guarded(P/'tmp/test-executable-preservation-normalization069001')
plan=json.loads(read(old/'plan.json'));result=json.loads(read(old/'result.json'))
assert result['all_original_bytes_preserved'] and result['files']==len(plan['rows'])==8
stage=guarded(P/'test-executable-relocation069001');stage.mkdir(mode=0o700,exist_ok=False)
guarded(stage/'controller.py').write_bytes(read(Path(__file__)))
sha=lambda raw:hashlib.sha256(raw).hexdigest()
rows=[]
for original,saved in zip(plan['rows'],result['rows']):
 source=guarded(Path(original['gzip_path']));assert source.parent==old
 info=source.lstat();assert stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid() and info.st_nlink==1
 raw=read(source);assert (len(raw),sha(raw))==(saved['gzip_bytes'],saved['gzip_sha256'])
 target=guarded(stage/source.name);os.link(source,target)
 assert read(target)==raw
 rows.append(dict(original_path=str(source),retained_path=str(target),bytes=len(raw),sha256=sha(raw),inode=info.st_ino,device=info.st_dev,mode=stat.S_IMODE(info.st_mode),uid=info.st_uid,gid=info.st_gid,atime_ns=info.st_atime_ns,mtime_ns=info.st_mtime_ns))
ledger=dict(format='core038.closed-cache-relocation069.v1',files=rows,original_plan_sha256=sha(read(old/'plan.json')),original_result_sha256=sha(read(old/'result.json')),original_bytes_preserved=True,validation_acceptance=False,restoration='Restore each original gzip path from its retained exact inode/bytes, verifying SHA/mode/owner/timestamps, before historical raw-only consumers; then use the original full standard gzip ledger to restore the executable. Original cache qualification and Native results are unchanged.')
ledgerPath=guarded(stage/'plan.json');ledgerPath.write_text(json.dumps(ledger,indent=2)+'\n')
public=guarded(F/'evidence/test-executable-relocation069001.json');public.write_bytes(read(ledgerPath))
sync_retained([stage/'controller.py',ledgerPath,public,*[row['retained_path'] for row in rows]],[stage,stage.parent,public.parent])
for row in rows:
 source=guarded(Path(row['original_path']));target=guarded(Path(row['retained_path']))
 assert source.lstat().st_ino==target.lstat().st_ino==row['inode'] and source.lstat().st_nlink==2
 assert sha(read(target))==sha(read(source))==row['sha256']
 source.unlink()
fd=os.open(old,os.O_DIRECTORY)
try:os.fsync(fd)
finally:os.close(fd)
print(json.dumps(dict(files=len(rows),temporary_bytes_reclaimed=sum(row['bytes'] for row in rows),same_complete_original_inodes=True,validation_acceptance=False)))
