"""Reclaim only archived library and probe copies to admit the frozen matrix."""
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
resource.setrlimit(resource.RLIMIT_FSIZE,(32*MIB,)*2)
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
usage,free=observe(g)
roots={f'tmpfs{i}':Path('/dev/shm')/f'behavior-core{suffix}-{uid}' for i,suffix in enumerate(
     ('134-journal-fault','133-recovery','132-content-retry','132-content','131-commit','130-replay','129-typed','129-typed-checked','129-typed-resumed','129-endpoint-checked'))}
charged=sum(footprints({k:v for k,v in roots.items() if v.exists()}).values())
admit(g.limits,{**usage,'temporary':usage['temporary']+charged},free,temporary_growth=65536)
custody_ends=P/'tmp/custody-journal134-release-fault/result.json'
custody_129=P/'tmp/custody-candidate129-typed/result.json'
known=[(path,json.loads(read(path))) for path in (custody_ends,custody_129)]
for path,row in known:
    assert row['exact_payloads_verified']
    archive=Path(row['archive']['path'])
    assert archive.parent==path.parent and checked_file(archive,26*MIB)==row['archive']
source_ends=known[0][1]
for tag,expected in source_ends['receipts'].items():
    assert tag in ('133','134') and checked_file(Path(expected['path']),MIB)==expected
    d=json.loads(read(Path(expected['path'])))
    assert all(c['group_empty'] and c['exit_code']==(101 if n=='fault-disabled' else 0) and c['stop_reason'] is None
               for n,c in d['commands'].items())
previous=json.loads(read(Path(known[1][1]['endpoint']['path'])))
assert previous['source_unchanged'] and previous['exact_unchanged_products']==22
assert all(c['group_empty'] and c['exit_code']==0 and c['stop_reason'] is None for c in previous['commands'].values())
names_129={'behavior_verify','behavior_store'}
keep='133/candidate_endpoint079'
assert keep in source_ends['members']
assert checked_file(Path(source_ends['members'][keep]['ref']['path']),32*MIB)==source_ends['members'][keep]['ref']
selections=[
    (known[0][0],known[0][1]['archive'],{label:info['ref'] for label,info in source_ends['members'].items() if label!=keep}),
    (known[1][0],known[1][1]['archive'],{label:info for label,info in known[1][1]['members'].items() if label in names_129}),
]

def metadata(path):
    info=path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_uid==uid
    return dict(mode=stat.S_IMODE(info.st_mode),uid=info.st_uid,gid=info.st_gid,mtime_ns=info.st_mtime_ns,
                atime_ns=info.st_atime_ns,inode=info.st_ino,dev=info.st_dev,bytes=info.st_size)

def observed(path,length):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME)
    with os.fdopen(fd,'rb') as f:
        return f.read(length+1)

members={}
for source,ref,selection in selections:
    with tarfile.open(ref['path'],mode='r:xz') as pack:
        for label,expected in sorted(selection.items()):
            node=pack.getmember(label)
            path=guarded(Path(expected['path']))
            assert path.parent in roots.values()
            assert node.isfile() and node.size==expected['bytes']
            stream=pack.extractfile(node)
            assert stream is not None
            archived=stream.read(node.size+1)
            assert len(archived)==expected['bytes'] and hashlib.sha256(archived).hexdigest()==expected['sha256']
            if len(sys.argv)>1 and not path.exists():
                members[str(path)]=dict(source=checked_file(source,MIB),archive=ref,member=label,ref=expected)
                continue
            info=metadata(path)
            assert info['bytes']==expected['bytes'] and observed(path,expected['bytes'])==archived
            members[str(path)]=dict(source=checked_file(source,MIB),archive=ref,member=label,
                                    ref=expected,metadata=info)
assert len(members)==11
w=guarded(P/'tmp/replay135-retired-archives')
ledger=w/'pre-retirement.json'
if len(sys.argv)>1:
    assert len(sys.argv)==3 and sys.argv[1]=='restore'
    path=guarded(Path(sys.argv[2]))
    tagged=json.loads(read(ledger))['members']
    entry=tagged[str(path)]
    assert {k:v for k,v in entry.items() if k!='metadata'}=={
        k:v for k,v in members[str(path)].items() if k!='metadata'}
    assert not path.exists()
    info=entry['metadata']
    length=entry['ref']['bytes']
    admit(g.limits,{**usage,'temporary':usage['temporary']+charged},free,temporary_growth=length+MIB)
    with tarfile.open(entry['archive']['path'],mode='r:xz') as pack:
        node=pack.getmember(entry['member'])
        assert node.isfile() and node.size==length
        stream=pack.extractfile(node)
        assert stream is not None
        payload=stream.read(length+1)
    assert hashlib.sha256(payload).hexdigest()==entry['ref']['sha256']
    stage=guarded(path.with_name(path.name+'.restore135'))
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
    assert observed(path,length)==payload
    m=metadata(path)
    assert all(m[key]==info[key] for key in ('mode','uid','gid','mtime_ns','atime_ns','bytes'))
    print(json.dumps(dict(path=str(path),restored_bytes=length,sha256=entry['ref']['sha256'])))
    sys.exit(0)

w.mkdir(mode=0o700)
with ledger.open('x') as out:
    out.write(json.dumps(dict(format='core038.frozen-matrix-retirement135.v1',
                              retained_endpoint=source_ends['members'][keep]['ref'],members=members,
                              temporary_usage_before=usage['temporary']+charged),indent=2)+'\n')
sync_retained([ledger],{w,w.parent})
allocation_check(allocation)
directories=set()
for name,entry in members.items():
    path=guarded(Path(name))
    assert metadata(path)==entry['metadata']
    assert hashlib.sha256(observed(path,entry['ref']['bytes'])).hexdigest()==entry['ref']['sha256']
    path.unlink()
    directories.add(path.parent)
sync_retained([],directories)
assert all(not Path(name).exists() for name in members)
outcome=dict(ledger=checked_file(ledger,MIB),released_bytes=sum(x['ref']['bytes'] for x in members.values()),
             removed_copies=len(members),same_bytes_verified=True,retained_endpoint=source_ends['members'][keep]['ref'])
with (w/'result.json').open('x') as out:
    out.write(json.dumps(outcome,indent=2)+'\n')
sync_retained([w/'result.json'],{w})
print(json.dumps(outcome))
