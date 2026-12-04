"""Reclaim closed074 raw cohorts after full public/private archive reconstruction."""
import gzip,hashlib,io,json,os,resource,stat,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from source_manifest import verify
from phase_profile_logic import require_closed
assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase47'))
resource.setrlimit(resource.RLIMIT_CPU,(180,180));resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
sha=lambda b:hashlib.sha256(b).hexdigest()
quality=json.loads(read(E/'current-native-quality-019.json'));verify(R,E,quality['files_manifest'])
closures=[]
for name in ['complete-endpoint074-retain001','complete-endpoint074-public-check001']:
    raw=read(E/name/'receipt.json');after=read(E/(name+'-source-after.json'));require_closed(json.loads(raw),json.loads(after),{0});closures.append(dict(run=name,receipt_sha256=sha(raw),source_after_sha256=sha(after)))
archive_root=guarded(E/'complete-original-endpoint-074');index=json.loads(read(archive_root/'index.json'))
encoded=read(archive_root/'manifest.json.gz');assert sha(encoded)==index['manifest_gzip_sha256']
with gzip.GzipFile(fileobj=io.BytesIO(encoded)) as stream:raw=stream.read(32*1024**2+1)
assert len(raw)<=32*1024**2;manifest=json.loads(raw)
archive=read(archive_root/'inputs.tar.xz');private=guarded(P/'complete-retention074001/inputs.tar.xz');assert archive==read(private)
assert (len(archive),sha(archive))==(index['archive_bytes'],index['archive_sha256'])
roots=[guarded(P/'tmp'/('complete074-'+case)) for case in ['smoke','n2-h8','n256-h8','n2-h128','n256-h128']]
rows=[];members={};actual=set();directories=[]
for root in roots:
    for current,dirs,names in os.walk(root):
        assert not any(n in ['parameters.bin','compression_prover_key.bin'] for n in dirs+names)
        path=guarded(Path(current));directories.append(dict(path=str(path),mode=stat.S_IMODE(path.lstat().st_mode)))
        for name in names:actual.add(str(guarded(path/name)))
for original in manifest['files']:
    if not original['name'].startswith('roots/'):continue
    row=dict(original);path=guarded(Path(row['source']));assert any(root in path.parents for root in roots)
    info=path.lstat();assert stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid() and info.st_nlink==1
    data=read(path);assert (len(data),sha(data),stat.S_IMODE(info.st_mode))==(row['original_bytes'],row['original_sha256'],row['mode'])
    row.update(inode=info.st_ino,device=info.st_dev,uid=info.st_uid,gid=info.st_gid)
    rows.append(row);members.setdefault(row['payload'],[]).append(row)
assert actual=={row['source'] for row in rows}
seen=set()
with tarfile.open(archive_root/'inputs.tar.xz','r|xz') as tar:
    for item in tar:
        if item.name not in members:continue
        assert item.isfile() and item.name not in seen and item.size<=32*1024**2
        data=tar.extractfile(item).read(32*1024**2+1)
        for row in members[item.name]:
            assert (len(data),sha(data))==(row['payload_bytes'],row['payload_sha256'])
            decoded=gzip.compress(data,compresslevel=1,mtime=0) if row['encoding']=='gzip-level1-mtime0' else data
            assert decoded==read(Path(row['source']))
        seen.add(item.name)
assert seen==set(members)
work=guarded(P/'closed-cohorts075001');work.mkdir(mode=0o700,exist_ok=False)
plan=dict(format='core038.closed074-cohort-preservation.v1',rows=rows,directories=directories,closures=closures,
          archive_path=str(private),archive_sha256=index['archive_sha256'],public_manifest=str(archive_root/'manifest.json.gz'),
          native_source_manifest=quality['files_manifest'],restoration=manifest['restoration'],restore_before_raw_only_consumers=True)
for path,data in [(work/'controller.py',read(Path(__file__))),(work/'plan.json',(json.dumps(plan,separators=(',',':'))+'\n').encode())]:
    with guarded(path).open('xb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
fd=os.open(work,os.O_RDONLY|os.O_DIRECTORY)
try:os.fsync(fd)
finally:os.close(fd)
for row in rows:
    path=guarded(Path(row['source']));data=read(path);info=path.lstat()
    assert (info.st_ino,info.st_dev,info.st_nlink,len(data),sha(data))==(row['inode'],row['device'],1,row['original_bytes'],row['original_sha256'])
    path.unlink()
for row in sorted(directories,key=lambda row:len(Path(row['path']).parts),reverse=True):guarded(Path(row['path'])).rmdir()
verify(R,E,quality['files_manifest'])
result=dict(format=plan['format'],files=len(rows),temporary_bytes_reclaimed=sum(row['original_bytes'] for row in rows),all_full_originals_retained=True,
            private_plan=str(work/'plan.json'),public_archive_sha256=index['archive_sha256'],restore_before_raw_only_consumers=True,protected_artifact_access=False)
guarded(E/'closed-cohorts-preservation-075.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
