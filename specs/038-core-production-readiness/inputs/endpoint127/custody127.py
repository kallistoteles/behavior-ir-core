"""Lossless archive of one exact closed lexical experiment library, plus exact-path restoration."""
import lzma
import hashlib
import json
import os
from pathlib import Path
import stat
import resource
import sys

here=Path(__file__).absolute().parent
p=Path('/var/tmp/behavior-ir-core036-v2/w039')
r=Path('/data/repos/behavior-ir-core-033')
f=r/'specs/038-core-production-readiness'
sys.path[:0]=[str(r/'experiments/kernel037'),str(f/'inputs')]
from runner import guarded, allocation_check
from run import select_allocation
assert p.name=='w039' and not (p/'active-tree.json').exists()
vault=f/'evidence/private-custody-127'
forbidden={'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'}
def safe(path):
    path=Path(path)
    assert path.is_absolute() and (path.is_relative_to(p) or path.is_relative_to(vault)) and not (forbidden & set(path.parts))
    return guarded(path)
def source_handle(path):
    return os.fdopen(os.open(safe(path),os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME),'rb')
def digest(stream, limit, sink=None):
    total=0
    h=hashlib.sha256()
    while block:=stream.read(65536):
        total+=len(block)
        assert total<=limit
        h.update(block)
        if sink is not None:
            sink.write(block)
    return dict(bytes=total,sha256=h.hexdigest())
def identity(path,limit):
    with source_handle(path) as raw:
        return digest(raw,limit)
def check_space(margin):
    root=os.statvfs(p)
    data=os.statvfs(r)
    assert root.f_bavail*root.f_frsize>=6*1024**3+margin
    assert data.f_bavail*data.f_frsize>=3792*1024**2
def syncdir(path):
    fd=os.open(safe(path),os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
def keep(path,document):
    with safe(path).open('x') as out:
        json.dump(document,out,indent=2)
        out.write('\n');out.flush();os.fsync(out.fileno())
    syncdir(path.parent)

if sys.argv[1:]==['archive']:
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    for kind,bound in [(resource.RLIMIT_AS,1024**3),(resource.RLIMIT_CPU,60),(resource.RLIMIT_CORE,0),
                       (resource.RLIMIT_FSIZE,6*1024**2)]:
        resource.setrlimit(kind,(bound,bound))
    allocation_check(select_allocation(f,'phase82'))
    # Reclamation writes only to /data, whose prospective floor still holds.
    data=os.statvfs(r)
    assert data.f_bavail*data.f_frsize>=3792*1024**2+6*1024**2
    raw=p/'tmp/decimal-core116'
    initial=json.loads(safe(raw/'result.json').read_bytes())
    closed=json.loads(safe(raw/'rebuild002/result.json').read_bytes())
    assert initial['source_copies_and_baseline_unchanged'] and closed['source_copies_and_baseline_unchanged']
    assert all(c['group_empty'] and c['stop_reason'] is None
               for result in (initial,closed) for c in result['commands'].values())
    assert all(c['exit_code']==0 for c in initial['commands'].values())
    assert closed['commands']['scoped-compile']['exit_code']==1
    ref=closed['candidate_library_snapshot']
    original=initial['candidate_libraries']['behavior_core']
    assert ref==dict(path=str(raw/'rebuild002/libbehavior_core.rlib'),bytes=16645128,
                     sha256='eaf450ecfa8c4b1f16a2c3d6ca3208a17e0e14626f55a9ffcd8325416f7f72a0')
    assert all(ref[k]==original[k] for k in ('bytes','sha256'))
    cases=[('lexical-candidate116',ref,None)]
    vault.mkdir(mode=0o700)
    removed=[]
    for label,ref,duplicate in cases:
        source=safe(ref['path'])
        info=source.lstat()
        assert stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid() and info.st_nlink==1
        limit=ref['bytes']
        assert 0<limit<=32*1024**2 and info.st_size==limit
        expected={k:ref[k] for k in ('bytes','sha256')}
        if duplicate:
            assert identity(duplicate,limit)==expected
        archive=safe(vault/(label+'.rlib.xz'))
        with source_handle(source) as raw,archive.open('xb') as packed:
            with lzma.LZMAFile(packed,mode='wb',preset=3) as encoded:
                assert digest(raw,limit,encoded)==expected
            packed.flush()
            os.fsync(packed.fileno())
        syncdir(vault)
        data=os.statvfs(r)
        assert data.f_bavail*data.f_frsize>=3792*1024**2
        with source_handle(archive) as raw,lzma.LZMAFile(raw) as g:
            assert digest(g,limit)==expected
        record=dict(source=str(source),payload=expected,archive=str(archive),
                    packed=identity(archive,12*1024**2),
                    duplicate=str(duplicate) if duplicate else None,
                    mode=stat.S_IMODE(info.st_mode),uid=info.st_uid,gid=info.st_gid,
                    mtime_ns=info.st_mtime_ns,atime_ns=info.st_atime_ns,inode=info.st_ino)
        assert record['packed']['bytes']<=6*1024**2 and record['packed']['bytes']<limit
        keep(vault/(label+'.json'),record)
        final=source.lstat()
        assert (final.st_dev,final.st_ino,final.st_size,final.st_mtime_ns)==(info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns)
        assert identity(source,limit)==expected
        source.unlink()
        syncdir(source.parent)
        keep(vault/(label+'-retired.json'),dict(source=str(source),absent=not source.exists(),metadata_sha256=identity(vault/(label+'.json'),16384)['sha256']))
        removed.append(record)
        print(label,limit,record['packed']['bytes'],flush=True)
    total=sum(x['payload']['bytes']-x['packed']['bytes'] for x in removed)
    keep(vault/'result.json',dict(records=removed,gross_apparent_bytes_reclaimed=total,scope='Closed 116 lexical candidate library snapshot retired after verified lossless XZ custody on /data and sync, with exact path restoration.'))
    print('Total apparent bytes reclaimed',total,flush=True)
elif len(sys.argv)==3 and sys.argv[1]=='restore':
    label=sys.argv[2]
    assert label in {'lexical-candidate116'}
    record=json.loads(safe(vault/(label+'.json')).read_bytes())
    path=safe(record['source'])
    assert not path.exists()
    assert record['uid']==os.getuid()
    limit=record['payload']['bytes']
    check_space(limit)
    archive=safe(record['archive'])
    assert identity(archive,12*1024**2)==record['packed']
    tmp=path.with_name(path.name+'.restore127')
    with source_handle(archive) as raw,lzma.LZMAFile(raw) as g,safe(tmp).open('xb') as out:
        assert digest(g,limit,out)==record['payload']
        out.flush();os.fsync(out.fileno())
    assert identity(tmp,limit)==record['payload']
    tmp.chmod(record['mode'])
    os.chown(tmp,record['uid'],record['gid'])
    os.utime(tmp,ns=(record['atime_ns'],record['mtime_ns']))
    os.link(tmp,path,follow_symlinks=False)
    tmp.unlink()
    syncdir(path.parent)
    restored=path.lstat()
    assert (restored.st_uid,restored.st_gid,stat.S_IMODE(restored.st_mode),restored.st_mtime_ns,restored.st_atime_ns)==(record['uid'],record['gid'],record['mode'],record['mtime_ns'],record['atime_ns'])
    assert identity(path,limit)==record['payload']
else:
    raise SystemExit('archive or restore LABEL')
