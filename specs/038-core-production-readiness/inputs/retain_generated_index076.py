"""Losslessly retain only the closed generated next-index cache; never publish opaque contents."""
import gzip,hashlib,json,os,resource,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from publication076 import git,index_digest
from retention_io068 import sync_retained
resource.setrlimit(resource.RLIMIT_CPU,(60,60));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase51'))
prior=json.loads(read(P/'record-publication-index076003/plan.json'))
assert git(['rev-parse','HEAD']).decode().strip()==prior['base'] and index_digest(Path(prior['original_index']))==prior['original_index_sha256']
assert json.loads(read(P/'record-index-reserve076003/result.json'))['all_original_paths_and_bytes_restored']
source=guarded(P/'tmp/publication-real-index076003/index');s=source.lstat()
assert stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and s.st_size<=40*1024**2
checksum=index_digest(source);target=guarded(source.with_suffix('.gz'));assert not target.exists()
with os.fdopen(os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as output:
 with source.open('rb') as raw,gzip.GzipFile(filename='',fileobj=output,mode='wb',compresslevel=1,mtime=0) as encoded:
  for block in iter(lambda:raw.read(65536),b''):encoded.write(block)
 output.flush();os.fsync(output.fileno())
h=hashlib.sha256();size=0
with gzip.open(target,'rb') as stream:
 for block in iter(lambda:stream.read(65536),b''):
  size+=len(block);assert size<=40*1024**2;h.update(block)
assert (size,h.hexdigest())==(s.st_size,checksum)==(source.stat().st_size,index_digest(source))
stage=guarded(P/'closed-generated-index076001');stage.mkdir(mode=0o700)
plan=dict(path=str(source),gzip=str(target),bytes=size,sha256=checksum,mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns,inode=s.st_ino,restoration='Restore the entire private generated index from gzip, verify all bytes/hash and metadata before raw-only consumers. This is a closed derived cache. Every original-index backup and the earliest raw user-staging backup remain untouched. Never publish opaque index contents.')
private=guarded(stage/'plan.json');private.write_text(json.dumps(plan,indent=2)+'\n');controller=guarded(stage/'controller.py');controller.write_bytes(read(Path(__file__)))
sync_retained([private,controller,target],[stage,stage.parent,source.parent])
assert source.lstat().st_ino==s.st_ino and index_digest(source)==checksum
source.unlink();sync_retained([],[source.parent])
result=dict(format='core038.closed-generated-index076.v1',complete_private_bytes_preserved=True,temporary_bytes_reclaimed=size-target.stat().st_size,opaque_contents_published=False,original_index_backups_untouched=True,whole_product_complete=False)
out=guarded(E/'closed-generated-index076.json');out.write_text(json.dumps(result,indent=2)+'\n');sync_retained([out],[E]);print(json.dumps(result))
