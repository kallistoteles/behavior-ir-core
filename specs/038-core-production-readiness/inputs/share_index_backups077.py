"""Share exact immutable private index backups; preserve every name and opaque byte."""
import gzip,hashlib,json,os,resource,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from publication076 import index_digest
from retention_io068 import sync_retained
def same_bytes(a,b):
 with a.open('rb') as x,b.open('rb') as y:
  while True:
   left=x.read(65536);right=y.read(65536);assert left==right
   if not left:return

resource.setrlimit(resource.RLIMIT_CPU,(120,120));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase52'))
paths=[guarded(P/('record-publication-index076'+n)/'original-index.gz') for n in ['001','002','003','004']];rows=[]
for path in paths:
 s=path.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and stat.S_IMODE(s.st_mode)==0o600 and s.st_size<=40*1024**2
 rows.append(dict(path=str(path),inode=s.st_ino,device=s.st_dev,nlink=s.st_nlink,bytes=s.st_size,sha256=index_digest(path),mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns))
assert len({(r['bytes'],r['sha256'],r['device'],r['mode'],r['uid'],r['gid']) for r in rows})==1
for path in paths:same_bytes(paths[2],path)
assert rows[0]['nlink']==rows[1]['nlink']==1 and rows[2]['inode']==rows[3]['inode'] and rows[2]['nlink']==rows[3]['nlink']==2
h=hashlib.sha256();size=0
with gzip.open(paths[2],'rb') as stream:
 for block in iter(lambda:stream.read(65536),b''):
  size+=len(block);assert size<=40*1024**2;h.update(block)
previous=json.loads(read(P/'record-publication-index076003/plan.json'));assert (size,h.hexdigest())==(previous['original_index_bytes'],previous['original_index_sha256'])
stage=guarded(P/'closed-opaque-backup-sharing077001');stage.mkdir(mode=0o700)
plan=dict(rows=rows,scope='Only four exact immutable private076 original-index.gz backups. Both standalone copies are merged into the complete two-name canonical inode group. Every name/full byte/mode/owner remains. Never publish opaque contents. Earliest raw original-index-before-publication.bin remains untouched.',restoration='Before modifying shared backup files or using independent inode/timestamp semantics restore independent complete copies and recorded per-path metadata.')
private=guarded(stage/'plan.json');private.write_text(json.dumps(plan,indent=2)+'\n');controller=guarded(stage/'controller.py');controller.write_bytes(read(Path(__file__)));sync_retained([private,controller,*paths],[stage,stage.parent,*[p.parent for p in paths]])
source=paths[2]
for i in [0,1]:
 target=paths[i];r=rows[i];s=target.lstat();t=source.lstat()
 assert (s.st_dev,s.st_ino,s.st_nlink,stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid,s.st_mtime_ns)==(r['device'],r['inode'],1,r['mode'],r['uid'],r['gid'],r['mtime_ns'])
 assert (t.st_dev,t.st_ino,t.st_nlink,stat.S_IMODE(t.st_mode),t.st_uid,t.st_gid,t.st_mtime_ns)==(rows[2]['device'],rows[2]['inode'],2+i,rows[2]['mode'],rows[2]['uid'],rows[2]['gid'],rows[2]['mtime_ns'])
 assert index_digest(source)==index_digest(target)==r['sha256'];same_bytes(source,target)
 temporary=guarded(target.with_name('original-index.gz.share077'));assert not temporary.exists();os.link(source,temporary);os.replace(temporary,target);assert index_digest(target)==r['sha256']
sync_retained([],[p.parent for p in paths]);result=dict(format='core038.opaque-backup-sharing077.v1',files=4,cache_bytes_reclaimed=2*rows[0]['bytes'],all_names_and_opaque_bytes_preserved=True,opaque_contents_published=False,earliest_raw_backup_untouched=True,whole_product_complete=False)
out=guarded(E/'opaque-backup-sharing077.json');out.write_text(json.dumps(result,indent=2)+'\n');sync_retained([out],[E]);print(json.dumps(result))
