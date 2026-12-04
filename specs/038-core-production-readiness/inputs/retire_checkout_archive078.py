"""Retire one closed checkout archive copy; keep exact private copies and published Git originals."""
import gzip,hashlib,io,json,os,resource,stat,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from source_manifest import verify
from retention_io068 import sync_retained
from publication076 import git,BRANCH
resource.setrlimit(resource.RLIMIT_CPU,(240,240));resource.setrlimit(resource.RLIMIT_AS,(8*1024**3,8*1024**3));resource.setrlimit(resource.RLIMIT_CORE,(0,0));os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase52'))
base='7bf7100d0373376ed91cb6c25377b5ff827eb6de';assert git(['rev-parse','HEAD']).decode().strip()==base
assert git(['ls-remote','origin',BRANCH]).decode().split()[0]==base
q=json.loads(read(E/'current-native-quality-021.json'));verify(R,E,q['files_manifest'])
sha=lambda raw:hashlib.sha256(raw).hexdigest();stage=guarded(P/'closed-checkout-archives078001');stage.mkdir(mode=0o700,exist_ok=False)
rows=[]
for version in ['076']:
 root=guarded(E/('complete-original-endpoint-'+version));path=guarded(root/'inputs.tar.xz');raw=read(path);s=path.lstat();index=json.loads(read(root/'index.json'))
 assert stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1
 assert (len(raw),sha(raw))==(index['archive_bytes'],index['archive_sha256'])
 relative=str(path.relative_to(R));assert git(['show',base+':'+relative])==raw
 encoded=read(root/'manifest.json.gz');assert sha(encoded)==index['manifest_gzip_sha256']
 with gzip.GzipFile(fileobj=io.BytesIO(encoded)) as stream:manifest_raw=stream.read(32*1024**2+1)
 assert len(manifest_raw)<=32*1024**2;manifest=json.loads(manifest_raw);members={}
 for row in manifest['files']:members.setdefault(row['payload'],[]).append(row)
 seen=set()
 with tarfile.open(fileobj=io.BytesIO(raw),mode='r|xz') as archive:
  for item in archive:
   assert item.isfile() and item.name in members and item.name not in seen and item.size<=32*1024**2
   payload=archive.extractfile(item).read(32*1024**2+1)
   for row in members[item.name]:
    assert (len(payload),sha(payload))==(row['payload_bytes'],row['payload_sha256'])
    restored=gzip.compress(payload,compresslevel=1,mtime=0) if row['encoding']=='gzip-level1-mtime0' else payload
    assert (len(restored),sha(restored))==(row['original_bytes'],row['original_sha256'])
   seen.add(item.name)
 assert seen==set(members) and len(seen)==index['members']
 copy=guarded(P/'borrowed-retention076001/inputs.tar.xz');assert read(copy)==raw
 rows.append(dict(path=str(path),copy=str(copy),bytes=len(raw),sha256=sha(raw),mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns,inode=s.st_ino,device=s.st_dev,files=index['files'],members=index['members'],public_git_commit=base,public_git_path=relative,public_url='https://github.com/kallistoteles/behavior-ir-core/blob/'+base+'/'+relative))
assert len(rows)==1 and sum(r['bytes'] for r in rows)<4*1024**2
plan=dict(format='core038.closed-checkout-archives078.v1',rows=rows,controller_sha256=sha(read(Path(__file__))),restoration='Restore each complete inputs.tar.xz from the exact retained private copy or its immutable published Git commit:path before historical raw-only consumers; verify bytes/SHA/mode/uid/gid/timestamps. Index, manifest and reports remain at their original paths. Current077 baseline archive remains present. Only checkout copies are retired; immutable public Git and exact private archives preserve all original evidence.',whole_product_complete=False)
private_plan=guarded(stage/'plan.json');private_plan.write_text(json.dumps(plan,indent=2)+'\n');controller=guarded(stage/'controller.py');controller.write_bytes(read(Path(__file__)))
public_plan=guarded(E/'closed-checkout-archives078-plan.json')
with public_plan.open('xb') as out:out.write(read(private_plan))
notes=[]
for row in rows:
 root=Path(row['path']).parent;note=guarded(root/'RESTORE.md')
 with note.open('x') as out:out.write('The local archive checkout copy was retired after complete public/private/Git reconstruction. The full original remains [at its immutable published Git version]('+row['public_url']+'). Restore inputs.tar.xz from that version or the private copy in evidence/closed-checkout-archives078-plan.json before historical raw-only consumers. Index, manifest and result are unchanged. Current study077 retains its complete archive.\n')
 notes.append(note)
sync_retained([private_plan,controller,Path(__file__),public_plan,*notes,*[Path(r['copy']) for r in rows]],[stage,stage.parent,E,F/'inputs',*[Path(r['path']).parent for r in rows]])
for row in rows:
 path=guarded(Path(row['path']));s=path.lstat();assert (s.st_ino,s.st_dev,s.st_nlink,stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid,s.st_mtime_ns,s.st_size)==(row['inode'],row['device'],1,row['mode'],row['uid'],row['gid'],row['mtime_ns'],row['bytes'])
 assert read(path)==read(Path(row['copy'])) and sha(read(path))==row['sha256'];path.unlink()
sync_retained([],[Path(r['path']).parent for r in rows]);verify(R,E,q['files_manifest'])
result=dict(format=plan['format'],files=1,data_bytes_reclaimed=sum(r['bytes'] for r in rows),all_full_originals_preserved=True,public_git_preserved=True,current077_archive_unchanged=True,whole_product_complete=False)
out=guarded(E/'closed-checkout-archives078-result.json')
with out.open('x') as stream:stream.write(json.dumps(result,indent=2)+'\n')
sync_retained([out],[E]);print(json.dumps(result))
