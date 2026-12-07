"""Preserve the exact closed 133 release and 134 fault binaries for reuse."""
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
uid=os.getuid()
assert not guarded(P/'active-tree.json').exists()
allocation=select_allocation(F,'phase84')
allocation_check(allocation)
profile,profile_sha=select_profile(F,'core-work10g75-root6g-data3792-active')
g=GateRunner37(profile_path=profile,expected_sha=profile_sha,allocation_path=allocation)
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
resource.setrlimit(resource.RLIMIT_CPU,(140,140))
resource.setrlimit(resource.RLIMIT_AS,(512*MIB,)*2)
resource.setrlimit(resource.RLIMIT_FSIZE,(26*MIB,)*2)
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
usage,free=observe(g)
roots={f'tmpfs{i}':Path('/dev/shm')/f'behavior-core{suffix}-{uid}' for i,suffix in enumerate(
     ('134-journal-fault','133-recovery','132-content-retry','132-content','131-commit','130-replay','129-typed','129-typed-checked','129-typed-resumed','129-endpoint-checked'))}
charged=sum(footprints({k:v for k,v in roots.items() if v.exists()}).values())
effective={**usage,'temporary':usage['temporary']+charged}
members={}
receipts={}
for label,key,directory in [('133','built_artifacts','recovery133'),('134','artifacts','journal134-fault')]:
    source=E/directory/'result.json'
    result=json.loads(read(source))
    assert all(c['group_empty'] and c['stop_reason'] is None and c['exit_code']==(101 if name=='fault-disabled' else 0)
               for name,c in result['commands'].items())
    receipts[label]=checked_file(source,MIB)
    expected_root=Path('/dev/shm')/f'behavior-core{label}-{"recovery" if label=="133" else "journal-fault"}-{uid}'
    for name,row in result[key].items():
        path=guarded(Path(row['path']))
        assert path.parent==expected_root
        if len(sys.argv)>1 and not path.exists():
            members[label+'/'+name]=dict(ref=row)
            continue
        info=path.lstat()
        assert checked_file(path,32*MIB)==row
        assert stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_uid==uid
        members[label+'/'+name]=dict(ref=row,mode=stat.S_IMODE(info.st_mode),uid=info.st_uid,gid=info.st_gid,
                                     mtime_ns=info.st_mtime_ns,atime_ns=info.st_atime_ns,inode=info.st_ino,dev=info.st_dev)
assert len(members)==10
w=guarded(P/'tmp/custody-journal134-release-fault')
archive=guarded(w/'binaries.tar.xz')
record=guarded(w/'result.json')
if len(sys.argv)>1:
    assert len(sys.argv)==3 and sys.argv[1]=='restore'
    name=sys.argv[2]
    sealed=json.loads(read(record))
    assert sealed['receipts']==receipts and sealed['archive']==checked_file(archive,26*MIB)
    info=sealed['members'][name]
    ref=info['ref']
    path=guarded(Path(ref['path']))
    assert path.parent in roots.values()
    assert not path.exists()
    admit(g.limits,effective,free,temporary_growth=ref['bytes']+MIB)
    with tarfile.open(archive,mode='r:xz') as pack:
        node=pack.getmember(name)
        assert node.isfile() and node.size==ref['bytes']
        stream=pack.extractfile(node)
        assert stream is not None
        payload=stream.read(node.size+1)
    assert len(payload)==ref['bytes'] and hashlib.sha256(payload).hexdigest()==ref['sha256']
    stage=guarded(path.with_name(path.name+'.restore134'))
    with stage.open('xb') as f:
        f.write(payload)
        f.flush()
        os.fchown(f.fileno(),info['uid'],info['gid'])
        os.fchmod(f.fileno(),info['mode'])
        os.utime(f.fileno(),ns=(info['atime_ns'],info['mtime_ns']))
        os.fsync(f.fileno())
    os.link(stage,path,follow_symlinks=False)
    stage.unlink()
    sync_retained([], {path.parent})
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME)
    with os.fdopen(fd,'rb') as f:
        assert f.read(ref['bytes']+1)==payload
    s=path.lstat()
    assert (stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid,s.st_mtime_ns,s.st_atime_ns)==tuple(
        info[k] for k in ('mode','uid','gid','mtime_ns','atime_ns'))
    print(json.dumps(dict(restored=name,bytes=ref['bytes'],sha256=ref['sha256'])))
    sys.exit(0)

admit(g.limits,effective,free,temporary_growth=27*MIB)
w.mkdir(mode=0o700)
with tarfile.open(archive,mode='x:xz',preset=3) as bundle:
    for label,info in sorted(members.items()):
        bundle.add(guarded(Path(info['ref']['path'])),arcname=label,recursive=False)
with tarfile.open(archive,mode='r:xz') as bundle:
    assert [m.name for m in bundle.getmembers()]==sorted(members)
    for member in bundle.getmembers():
        expected=members[member.name]['ref']
        assert member.isfile() and member.size==expected['bytes']
        stream=bundle.extractfile(member)
        assert stream is not None
        h=hashlib.sha256()
        for block in iter(lambda:stream.read(65536),b''):
            h.update(block)
        assert h.hexdigest()==expected['sha256']
        assert checked_file(Path(expected['path']),32*MIB)==expected
outcome=dict(format='core038.journal134-native-custody.v1',archive=checked_file(archive,26*MIB),
             receipts=receipts,members=members,prior_tmpfs_app_bytes=charged,
             exact_payloads_verified=True,scope='Additional durable native artifact archive. Resident copies retained.')
with record.open('x') as out:
    out.write(json.dumps(outcome,indent=2)+'\n')
sync_retained([archive,record],{w,w.parent})
print(json.dumps(dict(archive_bytes=outcome['archive']['bytes'],members=len(members))))
