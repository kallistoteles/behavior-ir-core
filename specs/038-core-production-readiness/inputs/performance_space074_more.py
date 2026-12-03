"""Preserve two exact published diagnostic manifests as complete standard gzip."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import resource
import stat
import sys

R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from publication073 import git
from source_manifest import verify

assert not guarded(P/'active-tree.json').exists()
resource.setrlimit(resource.RLIMIT_CPU,(20,20));resource.setrlimit(resource.RLIMIT_AS,(256*1024**2,256*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
quality=json.loads(read(F/'evidence/current-native-quality-019.json'));verify(R,F/'evidence',quality['files_manifest'])
base='25fe1d406309df6caab05706de620c978ad5dadc';assert git(['rev-parse','HEAD']).decode().strip()==base
stage=guarded(P/'performance-space074002');stage.mkdir(mode=0o700,exist_ok=False)
sha=lambda b:hashlib.sha256(b).hexdigest()
rows=[]
for folder in ['normalization-consequences-069','evaluation-completion-070']:
    path=guarded(F/'evidence'/folder/'manifest.json');raw=read(path);info=path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid() and info.st_nlink==1
    assert git(['show',base+':'+str(path.relative_to(R))])==raw
    encoded=gzip.compress(raw,compresslevel=1,mtime=0);assert gzip.decompress(encoded)==raw
    rows.append(dict(path=str(path),gzip_path=str(path.with_suffix('.json.gz')),bytes=len(raw),sha256=sha(raw),
        gzip_bytes=len(encoded),gzip_sha256=sha(encoded),inode=info.st_ino,device=info.st_dev,mode=stat.S_IMODE(info.st_mode),uid=info.st_uid,gid=info.st_gid,mtime_ns=info.st_mtime_ns))
plan=dict(format='core038.closed-manifests-preservation.v1',source_commit=base,rows=rows,native_source_manifest=quality['files_manifest'],
    restoration='Before historical raw-only consumers decode each complete standard gzip to the exact original path and verify full bytes/SHA/mode. Complete private raw backups and exact committed blobs also remain.',protected_artifact_access=False)
for path,data in [(stage/'controller.py',read(Path(__file__))),(stage/'plan.json',(json.dumps(plan,indent=2)+'\n').encode())]:
    with guarded(path).open('xb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
for i,row in enumerate(rows):
    source=guarded(Path(row['path']));target=guarded(Path(row['gzip_path']));raw=read(source);encoded=gzip.compress(raw,compresslevel=1,mtime=0)
    vfs=os.statvfs(F);assert vfs.f_bavail*vfs.f_frsize-len(encoded)-128*1024>=4009754624
    for path,data in [(stage/(str(i)+'-manifest.json'),raw),(target,encoded)]:
        with guarded(path).open('xb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
    for directory in [stage,target.parent]:
        fd=os.open(directory,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
    assert gzip.decompress(read(target))==read(source)==read(stage/(str(i)+'-manifest.json'))
    assert source.lstat().st_ino==row['inode'];source.unlink()
    guarded(target.parent/'RESTORE-MANIFEST-074.md').write_text('# Complete retained manifest\n\nThe full original manifest is now `manifest.json.gz`. Decode and verify the full original bytes/SHA/mode recorded in `../performance-space-074002.json` before historical raw-only consumers. Exact raw bytes also remain in the recorded Git commit and private backup.\n')
verify(R,F/'evidence',quality['files_manifest'])
plan.update(all_original_bytes_preserved=True,net_raw_bytes_reclaimed=sum(row['bytes']-row['gzip_bytes'] for row in rows))
guarded(F/'evidence/performance-space-074002.json').write_text(json.dumps(plan,indent=2)+'\n')
print(json.dumps(dict(files=len(rows),net_raw_bytes_reclaimed=plan['net_raw_bytes_reclaimed'],all_original_bytes_preserved=True)))
