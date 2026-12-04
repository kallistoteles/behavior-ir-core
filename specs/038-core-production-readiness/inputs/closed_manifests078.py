"""Preserve two closed published input lists as complete standard gzip files."""
import gzip,hashlib,io,json,os,resource,stat,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check,GateRunner37
from run import select_profile,select_allocation
from source_manifest import verify
from phase_profile_logic import require_closed
from retention_io068 import sync_retained
from guarded_storage078 import observe,admit
sha=lambda raw:hashlib.sha256(raw).hexdigest()


def main():
    resource.setrlimit(resource.RLIMIT_CPU,(180,180));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0));os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase52'))
    current=json.loads(read(E/'current-native-quality-021.json'));verify(R,E,current['files_manifest'])
    profile,checksum=select_profile(F,'data-reserve3824')
    gate=GateRunner37(profile_path=profile,expected_sha=checksum,allocation_path=select_allocation(F,'phase52'));gate.control_paths=(F,)
    usage,free=observe(gate);admit(gate.limits,usage,free,cache_growth=1024**2,evidence_growth=0,data_growth=0)
    work=guarded(P/'closed-manifests078001');work.mkdir(mode=0o700)
    rows=[];payloads=[];closures=[]
    for number in [19,20]:
        quality=json.loads(read(E/f'current-native-quality-{number:03}.json'));name=quality['run']
        path=guarded(E/name/'receipt.json')
        if path.exists():receipt=read(path)
        else:
            with gzip.GzipFile(fileobj=io.BytesIO(read(path.with_suffix('.json.gz')))) as stream:receipt=stream.read(32*1024**2+1)
        assert len(receipt)<=32*1024**2 and sha(receipt)==quality['receipt_sha256']
        after=read(E/(name+'-source-after.json'));assert sha(after)==quality['source_after_sha256']
        require_closed(json.loads(receipt),json.loads(after),{0});closures.append(dict(run=name,receipt_sha256=sha(receipt),source_after_sha256=sha(after)))
        ref=quality['files_manifest'];assert ref['path']!=current['files_manifest']['path']
        path=guarded(E/ref['path']);s=path.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1
        raw=read(path);assert (len(raw),sha(raw))==(ref['bytes'],ref['sha256'])
        encoded=gzip.compress(raw,compresslevel=1,mtime=0);assert gzip.decompress(encoded)==raw
        git='/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git'
        published=subprocess.check_output([git,'-c','gc.auto=0','show','7bf7100d0373376ed91cb6c25377b5ff827eb6de:'+str(path.relative_to(R))],cwd=R,timeout=30)
        assert published==raw
        rows.append(dict(path=str(path),gzip_path=str(path)+'.gz',private_payload=str(number)+'.json.gz',bytes=len(raw),sha256=sha(raw),gzip_bytes=len(encoded),gzip_sha256=sha(encoded),inode=s.st_ino,device=s.st_dev,mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns))
        payloads.append(encoded)
    assert len({row['path'] for row in rows})==2
    plan=dict(format='core038.closed-manifests078.v1',files=rows,closures=closures,published_commit='7bf7100d0373376ed91cb6c25377b5ff827eb6de',restoration='Decompress the complete adjacent standard gzip file to its exact recorded original path, verify full bytes/SHA/mode/uid/gid and restore timestamps before every historical raw-only consumer. Current quality021 input list is unchanged. Historical receipt meanings and source lists remain unchanged.',whole_product_complete=False)
    plan_bytes=(json.dumps(plan,indent=2)+'\n').encode();controller_bytes=read(Path(__file__))
    public_bytes=gzip.compress(plan_bytes,compresslevel=1,mtime=0)
    assert sum(map(len,payloads))+len(plan_bytes)+len(controller_bytes)+4096*(len(rows)+8)<=1024**2
    exact_peak=max(map(len,payloads))+len(public_bytes)+16384
    assert exact_peak<=128*1024
    admit(gate.limits,usage,free,cache_growth=1024**2,evidence_growth=exact_peak,data_growth=exact_peak)
    private=guarded(work/'plan.json');private.write_bytes(plan_bytes)
    controller=guarded(work/'controller.py');controller.write_bytes(controller_bytes)
    for row,payload in zip(rows,payloads):guarded(work/row['private_payload']).write_bytes(payload)
    public=guarded(E/'closed-manifests078-plan.json.gz');public.write_bytes(public_bytes)
    sync_retained([private,controller,Path(__file__),public,*[work/row['private_payload'] for row in rows]],[work,work.parent,E,F/'inputs'])
    for row,payload in zip(rows,payloads):
        assert len(payload)+len(read(public))+4096<=128*1024
        v=os.statvfs(E);assert v.f_bavail*v.f_frsize-len(payload)-16384>=4009754624
        target=guarded(Path(row['gzip_path']))
        with target.open('xb') as stream:stream.write(payload)
        assert sha(gzip.decompress(read(target)))==row['sha256']
        sync_retained([target],[E])
        path=guarded(Path(row['path']));s=path.lstat()
        assert (s.st_dev,s.st_ino,s.st_nlink,stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid,s.st_mtime_ns,s.st_size)==(row['device'],row['inode'],1,row['mode'],row['uid'],row['gid'],row['mtime_ns'],row['bytes'])
        assert sha(read(path))==row['sha256'];path.unlink();sync_retained([],[E])
    verify(R,E,current['files_manifest'])
    result=dict(format=plan['format'],files=2,net_data_bytes_reclaimed=sum(row['bytes']-row['gzip_bytes'] for row in rows),complete_originals_preserved=True,current_native_inputs_unchanged=True,whole_product_complete=False)
    target=guarded(E/'closed-manifests078-result.json');target.write_text(json.dumps(result,indent=2)+'\n');sync_retained([target],[E]);print(json.dumps(result))


if __name__=='__main__':main()
