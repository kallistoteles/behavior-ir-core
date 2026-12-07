"""Retain the four closed 131 profiler binaries before retiring those exact tmpfs files."""
import hashlib
import json
import os
from pathlib import Path
import resource
import stat
import sys
import tarfile

R=Path('/data/repos/behavior-ir-core-033')
F=R/'specs/038-core-production-readiness'
E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'), str(F/'inputs')]
from runner import read,guarded,allocation_check,GateRunner37
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit,footprints
from admission_native081 import checked_file
from retention_io068 import sync_retained

MIB=1024**2
assert not guarded(P/'active-tree.json').exists()
allocation=select_allocation(F,'phase83')
allocation_check(allocation)
profile,profile_sha=select_profile(F,'core-work10g75-root6g-data3792-active')
g=GateRunner37(profile_path=profile,expected_sha=profile_sha,allocation_path=allocation)
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
resource.setrlimit(resource.RLIMIT_CPU,(100,100))
resource.setrlimit(resource.RLIMIT_AS,(512*MIB,)*2)
resource.setrlimit(resource.RLIMIT_FSIZE,(16*MIB,)*2)
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
usage,free=observe(g)
source=E/'commit131-attribute/result.json'
result=json.loads(read(source))
assert result['source_unchanged'] and result['exact_unchanged_products']==22
assert result['restarted']['no_append'] and result['restarted']['exact_original_response']
assert all(c['exit_code']==0 and c['group_empty'] and c['stop_reason'] is None for c in result['commands'].values())
members=result['built_artifacts']
assert set(members)=={'behavior_store','behavior_engine','behavior_models','candidate_endpoint079'}
root=guarded(Path('/dev/shm')/f'behavior-core131-commit-{os.getuid()}')
ram_roots=[root,guarded(Path('/dev/shm')/f'behavior-core130-replay-{os.getuid()}')]
ram_roots.extend(guarded(Path('/dev/shm')/f'behavior-core129-{tag}-{os.getuid()}')
                 for tag in ('typed','typed-checked','typed-resumed','endpoint-checked'))
used=sum(footprints({f'i{i}':p for i,p in enumerate(ram_roots) if p.exists()}).values())
admit(g.limits,{**usage,'temporary':usage['temporary']+used},free,temporary_growth=16*MIB)
w=guarded(P/'tmp/custody-closed-commit131')
if len(sys.argv)>1:
    assert len(sys.argv)==3 and sys.argv[1]=='restore' and sys.argv[2] in members
    tag=sys.argv[2]
    sealed=json.loads(read(w/'pre-retirement.json'))
    assert sealed['members']==members
    stored=sealed['archive']
    assert checked_file(w/'binaries.tar.xz',16*MIB)==stored
    ref=members[tag]
    detail=sealed['metadata'][tag]
    path=guarded(Path(ref['path']))
    assert path.parent==root
    with tarfile.open(w/'binaries.tar.xz',mode='r:xz') as pack:
        member=pack.getmember(tag)
        assert member.isfile() and member.size==ref['bytes']
        stream=pack.extractfile(member)
        assert stream is not None
        payload=stream.read(member.size+1)
    assert len(payload)==ref['bytes'] and hashlib.sha256(payload).hexdigest()==ref['sha256']
    if not path.exists():
        admit(g.limits,{**usage,'temporary':usage['temporary']+used},free,temporary_growth=ref['bytes']+MIB)
        stage=guarded(path.with_name(path.name+'.restore132'))
        with stage.open('xb') as f:
            f.write(payload)
            f.flush()
            os.fchmod(f.fileno(),detail['mode'])
            os.fchown(f.fileno(),detail['uid'],detail['gid'])
            os.utime(f.fileno(),ns=(detail['atime_ns'],detail['mtime_ns']))
            os.fsync(f.fileno())
        os.link(stage,path,follow_symlinks=False)
        stage.unlink()
        sync_retained([], {root})
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME)
    with os.fdopen(fd,'rb') as f:
        assert f.read(ref['bytes']+1)==payload
    info=path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_nlink==1
    assert (stat.S_IMODE(info.st_mode),info.st_uid,info.st_gid,info.st_mtime_ns,info.st_atime_ns)==tuple(
        detail[field] for field in ('mode','uid','gid','mtime_ns','atime_ns'))
    print(json.dumps(dict(restored=tag,sha256=ref['sha256'],bytes=ref['bytes'])))
    sys.exit(0)
w.mkdir(mode=0o700)
archive=w/'binaries.tar.xz'
metadata={}
for label,ref in sorted(members.items()):
    path=guarded(Path(ref['path']))
    assert path.parent==root
    info=path.lstat()
    assert checked_file(path,32*MIB)==ref
    assert stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_uid==os.getuid()
    metadata[label]=dict(mode=stat.S_IMODE(info.st_mode),uid=info.st_uid,gid=info.st_gid,
                         mtime_ns=info.st_mtime_ns,atime_ns=info.st_atime_ns,inode=info.st_ino,dev=info.st_dev)
with tarfile.open(archive,mode='x:xz',preset=3) as bundle:
    for label,ref in sorted(members.items()):
        bundle.add(guarded(Path(ref['path'])),arcname=label,recursive=False)
with tarfile.open(archive,mode='r:xz') as bundle:
    assert {m.name for m in bundle.getmembers()}==set(members)
    for member in bundle.getmembers():
        expected=members[member.name]
        assert member.isfile() and member.size==expected['bytes']
        stream=bundle.extractfile(member)
        assert stream is not None
        h=hashlib.sha256()
        for block in iter(lambda:stream.read(65536),b''):
            h.update(block)
        assert h.hexdigest()==expected['sha256']
        assert checked_file(Path(expected['path']),32*MIB)==expected
admission=dict(format='core038.closed-attribute131-custody.v1',endpoint=checked_file(source,MIB),
               archive=checked_file(archive,16*MIB),members=members,metadata=metadata,
               prior_tmpfs_bytes=used,temporary_usage=usage['temporary'],temporary_cap=g.limits['temporary_bytes'],
               scope='Only the explicitly verified four closed binaries are retired. Staged sources and logs stay.',
               restoration='Use the closed-131 restore controller and this immutable pre-retirement record.')
before=w/'pre-retirement.json'
with before.open('x') as out:
    out.write(json.dumps(admission,indent=2)+'\n')
sync_retained([archive,before],{w,w.parent})
allocation_check(allocation)
for label,ref in sorted(members.items()):
    path=guarded(Path(ref['path']))
    s=path.lstat()
    m=metadata[label]
    assert (s.st_dev,s.st_ino,s.st_mtime_ns,s.st_nlink)==(m['dev'],m['inode'],m['mtime_ns'],1)
    assert checked_file(path,32*MIB)==ref
    path.unlink()
sync_retained([], {root})
assert all(not Path(ref['path']).exists() for ref in members.values())
record=dict(pre_retirement=checked_file(before,MIB),archive=admission['archive'],
            retired_members=len(members),released_bytes=sum(x['bytes'] for x in members.values()),
            same_bytes_verified=True)
final=w/'result.json'
with final.open('x') as out:
    out.write(json.dumps(record,indent=2)+'\n')
sync_retained([final],{w})
print(json.dumps(record))
