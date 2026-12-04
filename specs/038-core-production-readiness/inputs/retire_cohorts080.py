"""Reclaim closed079 raw cohorts after full public/private archive reconstruction."""
import gzip,hashlib,io,json,os,resource,stat,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation,select_profile
from runner import GateRunner37
from guarded_storage079 import observe,admit
from source_manifest import verify
from phase_profile_logic import require_closed
from retention_io068 import sync_retained
assert not guarded(P/'active-tree.json').exists()
resource.setrlimit(resource.RLIMIT_CPU,(180,180));resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3));resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_FSIZE,(32*1024**2,32*1024**2))
sha=lambda b:hashlib.sha256(b).hexdigest()
work=guarded(P/'closed-cohorts080001');work.mkdir(mode=0o700,exist_ok=False)
(work/'controller.py').write_bytes(read(Path(__file__)))
(work/'source-before.json').write_text(json.dumps(dict(controller_sha256=sha(read(Path(__file__))),scope='Full controller captured before allocation, profile, source or archive setup.'))+'\n')
allocation_check(select_allocation(F,'phase56'))
profile,profile_sha=select_profile(F,'data-reserve3824');gate=GateRunner37(profile_path=profile,expected_sha=profile_sha,allocation_path=select_allocation(F,'phase56'));gate.control_paths=(F,);usage,free=observe(gate);admit(gate.profile['limits'],usage,free,cache_growth=3*1024**2,evidence_growth=16*1024,data_growth=16*1024)
(work/'preflight.json').write_text(json.dumps(dict(usage=usage,free=free,cache_growth=3*1024**2,evidence_growth=16*1024,data_growth=16*1024))+'\n')
subject=json.loads(read(E/'current-native-quality-022.json'));verify(R,E,subject['files_manifest'])
closures=[]
for name in ['candidate079-retain-pack001','candidate079-retain-publish001','candidate079-public-check001']:
    raw=read(E/name/'receipt.json');after=read(E/(name+'-source-after.json'));require_closed(json.loads(raw),json.loads(after),{0});closures.append(dict(run=name,receipt_sha256=sha(raw),source_after_sha256=sha(after)))
archive_root=guarded(E/'complete-original-endpoint-079');index=json.loads(read(archive_root/'index.json'))
encoded=read(archive_root/'manifest.json.gz');assert sha(encoded)==index['manifest_gzip_sha256']
with gzip.GzipFile(fileobj=io.BytesIO(encoded)) as stream:raw=stream.read(32*1024**2+1)
assert len(raw)<=32*1024**2;manifest=json.loads(raw)
private=guarded(P/'candidate-retention079001/inputs.tar.xz');archive=read(private)
assert (len(archive),sha(archive))==(index['archive_bytes'],index['archive_sha256'])
assert archive==read(archive_root/'inputs.tar.xz')
roots=[guarded(P/'tmp'/('candidate079-'+case)) for case in ['smoke','n2-h8','n256-h8','n2-h128','n256-h128']]
rows=[];members={};actual=set();directories=[]
def inventory(root):
    info=root.lstat();assert stat.S_ISDIR(info.st_mode) and info.st_uid==os.getuid()
    directories.append(dict(path=str(root),mode=stat.S_IMODE(info.st_mode),uid=info.st_uid,gid=info.st_gid,mtime_ns=info.st_mtime_ns,atime_ns=info.st_atime_ns))
    for child in sorted(root.iterdir()):
        assert child.name not in ['parameters.bin','compression_prover_key.bin','core.mir']
        child=guarded(child);info=child.lstat()
        if stat.S_ISDIR(info.st_mode):inventory(child)
        else:
            assert stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid()
            actual.add(str(child))
for root in roots:inventory(root)
for original in manifest['files']:
    if not original['name'].startswith('roots/'):continue
    row=dict(original);candidate=Path(row['source']);assert not {'parameters.bin','compression_prover_key.bin','core.mir'}&set(candidate.parts);path=guarded(candidate);assert any(root in path.parents for root in roots)
    info=path.lstat();assert stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid() and info.st_nlink==1
    data=read(path);assert (len(data),sha(data),stat.S_IMODE(info.st_mode))==(row['original_bytes'],row['original_sha256'],row['mode'])
    row.update(inode=info.st_ino,device=info.st_dev,uid=info.st_uid,gid=info.st_gid,mtime_ns=info.st_mtime_ns,atime_ns=info.st_atime_ns)
    rows.append(row);members.setdefault(row['payload'],[]).append(row)
assert actual=={row['source'] for row in rows}
seen=set()
with tarfile.open(private,'r|xz') as tar:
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


plan=dict(format='core038.closed079-cohort-preservation080.v1',rows=rows,directories=directories,closures=closures,
          archive_path=str(private),archive_sha256=index['archive_sha256'],public_manifest=str(archive_root/'manifest.json.gz'),
          native_source_manifest=subject['files_manifest'],restoration=manifest['restoration'],restore_before_raw_only_consumers=True,scope='Gross temporary-role original bytes retired only after complete archive reconstruction. Private plan/controller allocation is separate; no global net-saving claim.')
assert len(json.dumps(plan,separators=(',',':')).encode())+len(read(Path(__file__)))+65536<3*1024**2
assert read(work/'controller.py')==read(Path(__file__))
for path,data in [(work/'plan.json',(json.dumps(plan,separators=(',',':'))+'\n').encode())]:
    with guarded(path).open('xb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
fd=os.open(work,os.O_RDONLY|os.O_DIRECTORY)
try:os.fsync(fd)
finally:os.close(fd)
sync_retained([work/'controller.py',work/'source-before.json',work/'preflight.json',work/'plan.json',private,archive_root/'manifest.json.gz',archive_root/'index.json'],[work,work.parent,private.parent,private.parent.parent,archive_root,E])
for row in rows:
    path=guarded(Path(row['source']));data=read(path);info=path.lstat()
    assert (info.st_ino,info.st_dev,info.st_nlink,stat.S_IMODE(info.st_mode),info.st_uid,info.st_gid,info.st_mtime_ns,len(data),sha(data))==(row['inode'],row['device'],1,row['mode'],row['uid'],row['gid'],row['mtime_ns'],row['original_bytes'],row['original_sha256'])
    path.unlink()
for row in sorted(directories,key=lambda row:len(Path(row['path']).parts),reverse=True):guarded(Path(row['path'])).rmdir()
sync_retained([],[P/'tmp'])
verify(R,E,subject['files_manifest'])
result=dict(format=plan['format'],files=len(rows),temporary_bytes_reclaimed=sum(row['original_bytes'] for row in rows),all_full_originals_retained=True,
            private_plan=str(work/'plan.json'),public_archive_sha256=index['archive_sha256'],restore_before_raw_only_consumers=True,protected_artifact_access=False)
guarded(E/'closed-cohorts-preservation-080.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
