"""Lossless bounded preservation/restoration of the two registered closed IRs."""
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
from runner import read,guarded,GateRunner37
from source_manifest import verify
from run import select_profile,select_allocation
from retention_io068 import sync_retained
resource.setrlimit(resource.RLIMIT_CPU,(60,60));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
mode=sys.argv[1];assert len(sys.argv)==2 and mode in ['preserve','restore']
assert not guarded(P/'active-tree.json').exists()
quality=json.loads(read(F/'evidence/current-native-quality-019.json'));assert len(verify(R,F/'evidence',quality['files_manifest']))==1631
stage=guarded(P/'admission-ir-preservation073001');sha=lambda raw:hashlib.sha256(raw).hexdigest()
profile,digest=select_profile(F,'data-reserve3824');observer=GateRunner37(profile_path=profile,expected_sha=digest,allocation_path=select_allocation(F,'phase46'))
observer.control_paths=(F,R/'docs/production.md',R/'scripts/check-boundary.sh',R/'scripts/tests/test_check_boundary.sh',R/'crates/behavior-cli/src/lib.rs',R/'crates/behavior-cli/tests/cli_delivery.rs')
before=observer.growth('admission');rows=[]
if mode=='preserve':
    stage.mkdir(mode=0o700,exist_ok=False)
    with guarded(stage/'controller.py').open('xb') as output:output.write(read(Path(__file__)));output.flush();os.fsync(output.fileno())
    for label,filename in [('nodup','admission-ir073.json'),('ordinary','admission-ir073-ordinary.json')]:
        registration=json.loads(read(F/'inputs'/filename));path=guarded(Path(registration['path']))
        assert path in [P/'typing-extractions/admission073poly001/behavior_core.llbc',P/'typing-extractions/admission073implicit001/behavior_core.llbc']
        info=path.lstat();assert stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid() and info.st_nlink==1 and info.st_size==registration['bytes']
        target=guarded(stage/(label+'.llbc.gz'));count=0;digest_value=hashlib.sha256()
        with target.open('xb') as output:
            with gzip.GzipFile(filename='',mode='wb',fileobj=output,compresslevel=1,mtime=0) as encoded:
                with path.open('rb') as source:
                    for block in iter(lambda:source.read(65536),b''):
                        count+=len(block);assert count<=registration['max_bytes'];digest_value.update(block);encoded.write(block)
                        assert output.tell()<=32*1024**2
            output.flush();os.fsync(output.fileno())
        assert count==registration['bytes'] and digest_value.hexdigest()==registration['sha256']
        size=0;decoded_hash=hashlib.sha256()
        with gzip.open(target,'rb') as source:
            for block in iter(lambda:source.read(65536),b''):
                size+=len(block);assert size<=registration['max_bytes'];decoded_hash.update(block)
        assert size==count and decoded_hash.hexdigest()==registration['sha256']
        rows.append(dict(registration=registration,gzip_path=str(target),gzip_bytes=target.stat().st_size,gzip_sha256=sha(read(target)),mode=stat.S_IMODE(info.st_mode),uid=info.st_uid,gid=info.st_gid,mtime_ns=info.st_mtime_ns,atime_ns=info.st_atime_ns,inode=info.st_ino,device=info.st_dev))
    plan=dict(format='core038.complete-admission-ir-preservation073.v1',rows=rows,scope='Only the two explicitly registered closed source-bound IRs. Complete gzip is synced and independently stream-decoded/hashed before unlink. Restore exact raw bytes/mode/owner/times before historical raw-only consumers; admission requires actual registered-role capacity. Parent failures and all source/commands/outputs remain unchanged. No proof acceptance.')
    guarded(stage/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    sync_retained([stage/'controller.py',stage/'plan.json',*[row['gzip_path'] for row in rows]],[stage,stage.parent])
    for row in rows:
        path=guarded(Path(row['registration']['path']));info=path.lstat()
        assert (info.st_ino,info.st_dev,info.st_nlink)==(row['inode'],row['device'],1)
        path.unlink();descriptor=os.open(path.parent,os.O_DIRECTORY);os.fsync(descriptor);os.close(descriptor)
else:
    plan=json.loads(read(stage/'plan.json'));rows=plan['rows']
    assert before['cache']+sum(row['registration']['bytes'] for row in rows)+2*1024**2<=observer.limits['cache_bytes']
    for row in rows:
        registration=row['registration'];path=guarded(Path(registration['path']));assert not path.exists()
        encoded=guarded(Path(row['gzip_path']));assert sha(read(encoded))==row['gzip_sha256']
        size=0;digest_value=hashlib.sha256()
        with path.open('xb') as output,gzip.open(encoded,'rb') as source:
            for block in iter(lambda:source.read(65536),b''):
                size+=len(block);assert size<=registration['max_bytes'];digest_value.update(block);output.write(block)
            output.flush();os.fsync(output.fileno())
        assert size==registration['bytes'] and digest_value.hexdigest()==registration['sha256']
        path.chmod(row['mode']);info=path.lstat();assert (info.st_uid,info.st_gid)==(row['uid'],row['gid'])
        os.utime(path,ns=(row['atime_ns'],row['mtime_ns']))
        descriptor=os.open(path.parent,os.O_DIRECTORY);os.fsync(descriptor);os.close(descriptor)
after=observer.growth('final')
assert after['cache']<=observer.limits['cache_bytes'] and after['temporary']<=observer.limits['temporary_bytes'] and after['artifacts']<=observer.limits['evidence_bytes']
result=dict(mode=mode,files=len(rows),before_exclusive_roles=before,after_exclusive_roles=after,raw_bytes=sum(row['registration']['bytes'] for row in rows),gzip_bytes=sum(row['gzip_bytes'] for row in rows),all_original_bytes_preserved=True,validation_acceptance=False)
guarded(stage/(mode+'-result.json')).write_text(json.dumps(result,indent=2)+'\n')
guarded(F/'evidence'/('admission073-ir-'+mode+'001.json')).write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
