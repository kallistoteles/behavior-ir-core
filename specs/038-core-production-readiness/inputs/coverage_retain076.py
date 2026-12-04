"""Losslessly consolidate superseded published coverage snapshots, preserving exact encodings."""
import gzip,hashlib,io,json,os,resource,stat,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from source_manifest import verify
from publication075 import git
from run import select_allocation
from retention_io068 import sync_retained
assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase49'))
resource.setrlimit(resource.RLIMIT_CPU,(240,240));resource.setrlimit(resource.RLIMIT_AS,(8*1024**3,8*1024**3));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda b:hashlib.sha256(b).hexdigest()
subject=json.loads(read(E/'borrowed076-core-green001-subject.json'));verify(R,E,subject['files_manifest'])
base='5809d079702e6dbd8d11cda5aa33d6df078b6828';assert git(['rev-parse','HEAD']).decode().strip()==base
prefix=E.relative_to(R);rows=[];payloads={}
tree=git(['ls-tree','-r','-l',base,'--',str(prefix)])
resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2))
for line in tree.decode().splitlines():
 header,name=line.split('\t',1);p=Path(name)
 if p.parent!=prefix or not p.name.startswith('coverage-') or not p.name.endswith('.json.gz'):continue
 path=guarded(R/p);raw=read(path);s=path.lstat()
 assert stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and len(raw)<=1024**2
 assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==header.split()[2]
 with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:data=stream.read(32*1024**2+1)
 assert len(data)<=32*1024**2
 levels=[level for level in [1,6,9] if gzip.compress(data,compresslevel=level,mtime=0)==raw];assert len(levels)==1
 key=sha(data)+'.payload';payloads.setdefault(key,data)
 rows.append(dict(path=p.name,bytes=len(raw),sha256=sha(raw),mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns,inode=s.st_ino,device=s.st_dev,payload=key,payload_bytes=len(data),payload_sha256=sha(data),gzip_level=levels[0]))
assert rows and sum(len(data) for data in payloads.values())<=256*1024**2
stage=guarded(P/'historical-coverage076001');stage.mkdir(mode=0o700,exist_ok=False)
for row in rows:
 with (stage/row['path']).open('xb') as stream:stream.write(read(E/row['path']));stream.flush();os.fsync(stream.fileno())
archive=stage/'inputs.tar.xz'
with tarfile.open(archive,'w:xz',preset=6) as tar:
 for name,data in sorted(payloads.items()):
  item=tarfile.TarInfo(name);item.size=len(data);item.mode=0o600;item.mtime=0;tar.addfile(item,io.BytesIO(data))
manifest=dict(format='core038.complete-historical-coverage076.v1',source_commit=base,rows=rows,archive_bytes=len(read(archive)),archive_sha256=sha(read(archive)),controller_sha256=sha(read(Path(__file__))),native_source_identity_only=subject['files_manifest'],restoration='Every payload is complete original JSON. Recreate each original coverage gzip with pinned Python gzip.compress(payload,compresslevel=row.gzip_level,mtime=0); verify entire original bytes/hash and restore recorded metadata before historical raw-only consumers. Full original encoded copies remain privately and in the recorded immutable Git commit. Current coverage.json.gz is untouched.',validation_acceptance=False)
aliases={}
for row in rows:aliases.setdefault(row['payload'],[]).append(row)
seen=set()
with tarfile.open(archive,'r|xz') as tar:
 for item in tar:
  assert item.isfile() and item.name in aliases and item.name not in seen and item.size<=32*1024**2
  data=tar.extractfile(item).read(32*1024**2+1)
  for row in aliases[item.name]:
   assert (len(data),sha(data))==(row['payload_bytes'],row['payload_sha256'])
   assert gzip.compress(data,compresslevel=row['gzip_level'],mtime=0)==read(E/row['path'])==read(stage/row['path'])
  seen.add(item.name)
assert seen==set(aliases)
packed=gzip.compress((json.dumps(manifest,indent=2)+'\n').encode(),compresslevel=1,mtime=0)
v=os.statvfs(E);assert v.f_bavail*v.f_frsize-len(read(archive))-len(packed)-65536>=4009754624
target=guarded(E/'historical-coverage-076');target.mkdir(mode=0o700,exist_ok=False)
plan_path=stage/'plan.json';plan_path.write_text(json.dumps(manifest,indent=2)+'\n');(stage/'controller.py').write_bytes(read(Path(__file__)))
for path,data in [(target/'inputs.tar.xz',read(archive)),(target/'manifest.json.gz',packed)]:
 with path.open('xb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
sync_retained([archive,plan_path,stage/'controller.py',target/'inputs.tar.xz',target/'manifest.json.gz']+[stage/r['path'] for r in rows],[stage,stage.parent,target,E])
for row in rows:
 path=guarded(E/row['path']);s=path.lstat();raw=read(path)
 assert (s.st_ino,s.st_dev,s.st_nlink,len(raw),sha(raw))==(row['inode'],row['device'],1,row['bytes'],row['sha256'])
 path.unlink()
sync_retained([],[E]);verify(R,E,subject['files_manifest'])
result=dict(format=manifest['format'],files=len(rows),full_original_bytes=sum(r['bytes'] for r in rows),archive_bytes=manifest['archive_bytes'],net_payload_bytes_reclaimed=sum(r['bytes'] for r in rows)-manifest['archive_bytes']-len(packed),archive_sha256=manifest['archive_sha256'],all_full_originals_retained=True,restore_before_raw_only_consumers=True,validation_acceptance=False)
out=E/'historical-coverage-retention-076.json';out.write_text(json.dumps(result,indent=2)+'\n')
note=E/'RESTORE-HISTORICAL-COVERAGE-076.md';note.write_text('# Complete historical coverage snapshots\n\nFull original JSON payloads and each exact gzip reconstruction level, hash and metadata are retained in historical-coverage-076/inputs.tar.xz and its complete manifest.json.gz. Restore the exact original gzip path before historical raw-only consumers, using the manifest restoration procedure. Current coverage.json.gz is unchanged; no historical validation status is promoted.\n')
sync_retained([out,note],[E]);print(json.dumps(result))
