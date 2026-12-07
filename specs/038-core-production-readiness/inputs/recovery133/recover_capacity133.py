"""Recover temporary capacity from three verified archived 132 binaries from their verified custody archives."""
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
labels={
    '132': ('candidate132-content-retry','custody-borrowed-candidate132','132-content-retry',
            {'candidate_endpoint079','behavior_engine','probe'}),
}
assert not guarded(P/'active-tree.json').exists()
allocation=select_allocation(F,'phase83')
allocation_check(allocation)
profile,profile_sha=select_profile(F,'core-work10g75-root6g-data3792-active')
g=GateRunner37(profile_path=profile,expected_sha=profile_sha,allocation_path=allocation)
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
resource.setrlimit(resource.RLIMIT_CPU,(100,100))
resource.setrlimit(resource.RLIMIT_AS,(512*MIB,)*2)
resource.setrlimit(resource.RLIMIT_FSIZE,(32*MIB,)*2)
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
usage,free=observe(g)
ram={f'tmpfs{i}':Path('/dev/shm')/f'behavior-core{suffix}-{uid}' for i,suffix in enumerate(
     ('133-recovery','132-content-retry','132-content','131-commit','130-replay','129-typed','129-typed-checked','129-typed-resumed','129-endpoint-checked'))}
charged=sum(footprints({k:v for k,v in ram.items() if v.exists()}).values())
w=guarded(E/'recovery133-capacity-recovery')
records={}
selected={}
for tag,(run,custody,ram_name,names) in labels.items():
    src=E/run/'result.json'
    result=json.loads(read(src))
    custody_path=P/'tmp'/custody/'result.json'
    saved=json.loads(read(custody_path))
    assert saved['exact_payloads_verified'] and saved['endpoint']==checked_file(src,MIB)
    assert saved['members']==result['built_artifacts']
    assert result['source_unchanged'] and result['exact_unchanged_products']==22
    assert all(c['exit_code']==0 and c['group_empty'] and c['stop_reason'] is None for c in result['commands'].values())
    archive=guarded(Path(saved['archive']['path']))
    assert archive.parent==custody_path.parent and checked_file(archive,24*MIB)==saved['archive']
    ram_root=guarded(Path('/dev/shm')/f'behavior-core{ram_name}-{uid}')
    records[tag]=dict(archive=saved['archive'], custody=checked_file(custody_path,MIB))
    for label in sorted(names):
        ref=saved['members'][label]
        path=guarded(Path(ref['path']))
        assert path.parent==ram_root
        selected[(tag,label)]=ref

def archived(tag,label):
    ref=selected[tag,label]
    archive=Path(records[tag]['archive']['path'])
    with tarfile.open(archive,mode='r:xz') as pack:
        member=pack.getmember(label)
        assert member.isfile() and member.size==ref['bytes']
        stream=pack.extractfile(member)
        assert stream is not None
        payload=stream.read(member.size+1)
    assert len(payload)==ref['bytes'] and hashlib.sha256(payload).hexdigest()==ref['sha256']
    return payload

def file_metadata(path):
    s=path.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==uid
    return dict(mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,mtime_ns=s.st_mtime_ns,
                atime_ns=s.st_atime_ns,inode=s.st_ino,dev=s.st_dev)

def file_bytes(path,size):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME)
    with os.fdopen(fd,'rb') as f:
        return f.read(size+1)

ledger=w/'pre-retirement.json'
if len(sys.argv)>1:
    assert len(sys.argv)==4 and sys.argv[1]=='restore'
    tag,label=sys.argv[2:]
    ref=selected[tag,label]
    sealed=json.loads(read(ledger))
    item=sealed['selected'][tag+':'+label]
    assert item['ref']==ref and sealed['collections']==records
    metadata=item['metadata']
    path=guarded(Path(ref['path']))
    payload=archived(tag,label)
    if not path.exists():
        admit(g.limits,{**usage,'temporary':usage['temporary']+charged},free,temporary_growth=ref['bytes']+MIB)
        stage=guarded(path.with_name(path.name+'.restore133'))
        with stage.open('xb') as f:
            f.write(payload)
            f.flush()
            os.fchmod(f.fileno(),metadata['mode'])
            os.fchown(f.fileno(),metadata['uid'],metadata['gid'])
            os.utime(f.fileno(),ns=(metadata['atime_ns'],metadata['mtime_ns']))
            os.fsync(f.fileno())
        os.link(stage,path,follow_symlinks=False)
        stage.unlink()
        sync_retained([], {path.parent})
    assert file_bytes(path,ref['bytes'])==payload
    m=file_metadata(path)
    assert all(m[k]==metadata[k] for k in ('mode','uid','gid','mtime_ns','atime_ns'))
    print(json.dumps(dict(restored=tag+':'+label,bytes=ref['bytes'],sha256=ref['sha256'])))
    sys.exit(0)

assert len(selected)==3
members={}
for (tag,label),ref in selected.items():
    payload=archived(tag,label)
    path=guarded(Path(ref['path']))
    metadata=file_metadata(path)
    assert file_bytes(path,ref['bytes'])==payload
    members[tag+':'+label]=dict(ref=ref,metadata=metadata)
released=sum(item['ref']['bytes'] for item in members.values())
# This closure step records evidence on the data volume and releases existing
# tmpfs files. It writes no temporary files and admits the measured projection.
admit(g.limits,{**usage,'temporary':usage['temporary']+charged-released},free,
      evidence_growth=32768,data_growth=32768)
w.mkdir(mode=0o700)
with ledger.open('x') as out:
    out.write(json.dumps(dict(format='core038.replay-and-borrowed-candidate-retirement133.v1',
                              collections=records,selected=members,prior_tmpfs_bytes=charged,
                              temporary_usage=usage['temporary'],temporary_cap=g.limits['temporary_bytes'],
                              measured_combined_temporary=usage['temporary']+charged,
                              projected_combined_temporary=usage['temporary']+charged-released),indent=2)+'\n')
sync_retained([ledger],{w,w.parent})
allocation_check(allocation)
directories=set()
for (tag,label),ref in selected.items():
    path=guarded(Path(ref['path']))
    metadata=members[tag+':'+label]['metadata']
    assert file_metadata(path)==metadata
    assert hashlib.sha256(file_bytes(path,ref['bytes'])).hexdigest()==ref['sha256']
    path.unlink()
    directories.add(path.parent)
sync_retained([],directories)
assert all(not Path(ref['path']).exists() for ref in selected.values())
audit=dict(ledger=checked_file(ledger,MIB),released_bytes=sum(x['bytes'] for x in selected.values()),
           removed_copies=len(selected),same_bytes_verified=True)
with (w/'result.json').open('x') as out:
    out.write(json.dumps(audit,indent=2)+'\n')
sync_retained([w/'result.json'],{w})
print(json.dumps(audit))
