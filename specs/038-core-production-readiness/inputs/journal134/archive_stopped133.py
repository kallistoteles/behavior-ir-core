"""Preserve stopped 133 linker products and restore their original bytes and metadata."""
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
from guarded_inventory076 import walk_regular_files
from admission_native081 import checked_file
from retention_io068 import sync_retained

MIB=1024**2
uid=os.getuid()
scopes=('recovery133-tests','recovery133-tests-retry','recovery133-tests-final')
forbidden={'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json','..'}
assert not guarded(P/'active-tree.json').exists()
allocation=select_allocation(F,'phase84')
allocation_check(allocation)
profile,profile_sha=select_profile(F,'core-work10g75-root6g-data3792-active')
g=GateRunner37(profile_path=profile,expected_sha=profile_sha,allocation_path=allocation)
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
resource.setrlimit(resource.RLIMIT_CPU,(100,100))
resource.setrlimit(resource.RLIMIT_AS,(512*MIB,)*2)
resource.setrlimit(resource.RLIMIT_FSIZE,(20*MIB,)*2)
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
usage,free=observe(g)
ram={f'tmpfs{i}':Path('/dev/shm')/f'behavior-core{suffix}-{uid}' for i,suffix in enumerate(
     ('133-recovery','132-content-retry','132-content','131-commit','130-replay','129-typed','129-typed-checked','129-typed-resumed','129-endpoint-checked'))}
charged=sum(footprints({k:v for k,v in ram.items() if v.exists()}).values())
effective={**usage,'temporary':usage['temporary']+charged}
root=guarded(P/'tmp')
w=guarded(root/'closed-journal133-custody134')
ledger=guarded(w/'pre-retirement.json')
archive=guarded(w/'scratch.tar.xz')
receipts={}
for label in scopes:
    path=E/label/'result.json'
    result=json.loads(read(path))
    attempt=result['commands']['build-journal_backend']
    assert attempt['exit_code']==-9 and attempt['group_empty']
    assert all(c['group_empty'] for c in result['commands'].values())
    receipts[label]=checked_file(path,MIB)

def safe(name):
    rel=Path(name)
    assert not rel.is_absolute() and not (set(rel.parts)&forbidden)
    assert len(rel.parts)>1 and rel.parts[0] in scopes
    return guarded(root/rel)

def opened(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME)
    return os.fdopen(fd,'rb')

def digest(stream):
    h=hashlib.sha256()
    for block in iter(lambda:stream.read(65536),b''):
        h.update(block)
    return h.hexdigest()

def metadata(path):
    info=path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_uid==uid
    return dict(bytes=info.st_size,mode=stat.S_IMODE(info.st_mode),uid=info.st_uid,gid=info.st_gid,
                mtime_ns=info.st_mtime_ns,atime_ns=info.st_atime_ns,inode=info.st_ino,dev=info.st_dev)

def check_metadata(actual,wanted):
    return all(actual[k]==wanted[k] for k in ('bytes','mode','uid','gid','mtime_ns','atime_ns'))

if len(sys.argv)>1:
    assert len(sys.argv)==3 and sys.argv[1]=='restore' and sys.argv[2] in scopes
    prefix=sys.argv[2]+'/'
    documented=json.loads(read(ledger))
    assert documented['archive']==checked_file(archive,20*MIB) and documented['stopped_receipts']==receipts
    selected={n:m for n,m in documented['members'].items() if n.startswith(prefix)}
    assert selected
    growth=sum(info['bytes'] for n,info in selected.items() if not safe(n).exists()) + MIB
    admit(g.limits,effective,free,temporary_growth=growth)
    synced=set()
    with tarfile.open(archive,mode='r:xz') as pack:
        for name,info in selected.items():
            path=safe(name)
            if not path.exists():
                entry=pack.getmember(name)
                assert entry.isfile() and entry.size==info['bytes']
                stream=pack.extractfile(entry)
                assert stream is not None
                data=stream.read(info['bytes']+1)
                assert len(data)==info['bytes'] and hashlib.sha256(data).hexdigest()==info['sha256']
                stage=safe(name+'.restore134')
                with stage.open('xb') as f:
                    f.write(data)
                    f.flush()
                    os.fchown(f.fileno(),info['uid'],info['gid'])
                    os.fchmod(f.fileno(),info['mode'])
                    os.utime(f.fileno(),ns=(info['atime_ns'],info['mtime_ns']))
                    os.fsync(f.fileno())
                os.link(stage,path,follow_symlinks=False)
                stage.unlink()
                synced.add(path.parent)
            with opened(path) as f:
                assert digest(f)==info['sha256']
            assert check_metadata(metadata(path),info)
    sync_retained([],synced)
    print(json.dumps(dict(restored_files=len(selected),scope=sys.argv[2])))
    sys.exit(0)

admit(g.limits,effective,free,temporary_growth=21*MIB)
members={}
for scope in scopes:
    for path in walk_regular_files(root/scope,ignored_names=frozenset({'feature-before038.json'})):
        name=str(path.relative_to(root))
        path=safe(name)
        entry=metadata(path)
        with opened(path) as f:
            entry['sha256']=digest(f)
        members[name]=entry
assert 1<len(members)<160
assert sum(row['bytes'] for row in members.values())>40*MIB
w.mkdir(mode=0o700)
with tarfile.open(archive,mode='x:xz',preset=3) as pack:
    for name,item in sorted(members.items()):
        node=tarfile.TarInfo(name)
        for key in ('mode','uid','gid'):
            setattr(node,key,item[key])
        node.size=item['bytes']
        node.mtime=item['mtime_ns']//10**9
        with opened(safe(name)) as f:
            pack.addfile(node,f)
with tarfile.open(archive,mode='r:xz') as pack:
    assert [entry.name for entry in pack.getmembers()]==sorted(members)
    for entry in pack.getmembers():
        expected=members[entry.name]
        assert entry.isfile() and entry.size==expected['bytes']
        stream=pack.extractfile(entry)
        assert stream is not None and digest(stream)==expected['sha256']
ref=checked_file(archive,20*MIB)
documented=dict(format='core038.closed-journal133-custody134.v1',archive=ref,members=members,
                stopped_receipts=receipts,observed_usage=effective,
                prospective_archive_and_ledger_limit=21*MIB,restore='Run this controller with restore and the original scope name.')
with ledger.open('x') as out:
    out.write(json.dumps(documented,indent=2)+'\n')
sync_retained([archive,ledger],{w,w.parent})
allocation_check(allocation)
directories=set()
for name,expected in members.items():
    path=safe(name)
    now=metadata(path)
    assert check_metadata(now,expected) and all(now[k]==expected[k] for k in ('dev','inode'))
    with opened(path) as f:
        assert digest(f)==expected['sha256']
    path.unlink()
    directories.add(path.parent)
sync_retained([],directories)
assert all(not safe(name).exists() for name in members)
outcome=dict(archive=ref,ledger=checked_file(ledger,MIB),
             retained_files=len(members),released_bytes=sum(m['bytes'] for m in members.values()),
             bytes_and_metadata_verified=True)
final=w/'result.json'
with final.open('x') as out:
    out.write(json.dumps(outcome,indent=2)+'\n')
sync_retained([final],{w})
print(json.dumps(outcome))
