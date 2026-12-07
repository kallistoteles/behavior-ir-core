"""Preserve closed metadata and the resource-stopped link output."""
import lzma
from pathlib import Path
import sys
import json
import hashlib
import os
import resource
import stat

from custody129 import R,F,P,V,W,allocation_check,select_allocation,data_floor,save,read,guarded,open_raw,digest,packed_identity,sync_retained

AUX = V/'auxiliary'


def hash_bytes(blob):
    return dict(bytes=len(blob),sha256=hashlib.sha256(blob).hexdigest())


def retire():
    assert not (P/'active-tree.json').exists()
    data_floor(R,3792*1024**2,3*1024**2)
    AUX.mkdir(mode=0o700)
    original=json.loads(read(V/'result.json'))['records']
    history=json.loads(read(F/'evidence/decimal-core-integration116.json'))['fresh_wrong_and_scoped']
    claims=[]
    for label,key in [('lexical-candidate-alias','stale_wrong_unit'),('lexical-mutation','wrong_unit')]:
        case=original[label]
        raw_name=next(name for name in history[key]['filenames'] if name.endswith('.rmeta'))
        path=guarded(Path(raw_name))
        assert path.parent==W/'deps' and path.name in {
            'libbehavior_core-a3b8bec3dbe8598f.rmeta','libbehavior_core-2e0af3d52201bcdd.rmeta'}
        with open_raw(path) as stream:
            value=stream.read(8*1024**2)
        archive=Path(case['archive'])
        assert packed_identity(archive)==case['packed']
        with open_raw(archive) as packed,lzma.LZMAFile(packed) as reader:
            body=reader.read(24*1024**2)
        assert hash_bytes(body)==case['payload']
        at=body.find(value)
        assert at>=0 and body.count(value)==1
        claims.append((path,hash_bytes(value),archive,case['packed'],case['payload'],at))
    run=P/'tmp/candidate129-probe-retry'
    result=json.loads(read(run/'result.json'))
    c=result['commands']['build-probe']
    assert result['source_unchanged'] and result['local_peak_bytes']>4*1024**2
    assert c['exit_code']==0 and c['group_empty'] and c['stop_reason'] is None
    path=guarded(run/'candidate-probe')
    assert c['argv'][-2:]==['-o',str(path)]
    value=read(path)
    assert hash_bytes(value)==dict(bytes=4781704,sha256='b8b6d87c7b81aa25e88850b1eda370b43c2c49297e73eea8ea4c9c7be7b003c3')
    dest=AUX/'stopped-link.xz'
    with dest.open('xb') as packed:
        with lzma.LZMAFile(packed,mode='wb',preset=3) as stream:
            stream.write(value)
        packed.flush()
        os.fsync(packed.fileno())
    sync_retained([dest],[AUX])
    data_floor(R,3792*1024**2)
    claims.append((path,hash_bytes(value),dest,packed_identity(dest),hash_bytes(value),0))
    manifest=[]
    for path,payload,archive,packed,original_payload,offset in claims:
        s=path.lstat()
        assert stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and s.st_size==payload['bytes']
        assert packed_identity(archive)==packed
        with open_raw(archive) as raw,lzma.LZMAFile(raw) as stream:
            body=stream.read(24*1024**2)
        assert hash_bytes(body)==original_payload
        assert hash_bytes(body[offset:offset+payload['bytes']])==payload
        assert hash_bytes(read(path))==payload
        manifest.append(dict(path=str(path),payload=payload,archive=str(archive),packed=packed,
                             offset=offset,original_payload=original_payload,
                             inode=s.st_ino,dev=s.st_dev,mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,
                             gid=s.st_gid,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns))
    save(AUX/'restore-map.json',manifest)
    for m in manifest:
        path=Path(m['path'])
        s=path.lstat()
        assert (s.st_ino,s.st_dev,s.st_mtime_ns)==(m['inode'],m['dev'],m['mtime_ns'])
        assert hash_bytes(read(path))==m['payload']
        path.unlink()
    sync_retained([], {Path(m['path']).parent for m in manifest})
    save(AUX/'result.json',dict(records=manifest,root_apparent_bytes_reclaimed=sum(m['payload']['bytes'] for m in manifest),
                               new_data_bytes=packed_identity(dest)['bytes'],all_retired=all(not Path(m['path']).exists() for m in manifest)))
    print('retained three exact payloads, reclaimed',sum(m['payload']['bytes'] for m in manifest))


def restore(index):
    rows=json.loads(read(AUX/'restore-map.json'))
    assert len(rows)==3 and 0<=index<=2
    m=rows[index]
    approved={W/'deps/libbehavior_core-a3b8bec3dbe8598f.rmeta',
              W/'deps/libbehavior_core-2e0af3d52201bcdd.rmeta',
              P/'tmp/candidate129-probe-retry/candidate-probe'}
    path=guarded(Path(m['path']))
    assert path in approved and not path.exists()
    data_floor(P,6*1024**3,m['payload']['bytes']+65536)
    archive=Path(m['archive'])
    assert packed_identity(archive)==m['packed']
    with open_raw(archive) as packed,lzma.LZMAFile(packed) as stream:
        raw=stream.read(24*1024**2)
    assert hash_bytes(raw)==m['original_payload']
    body=raw[m['offset']:m['offset']+m['payload']['bytes']]
    assert hash_bytes(body)==m['payload']
    tmp=guarded(path.with_name(path.name+'.restore129'))
    with tmp.open('xb') as stream:
        stream.write(body)
        stream.flush()
        os.fsync(stream.fileno())
    tmp.chmod(m['mode'])
    os.chown(tmp,m['uid'],m['gid'])
    os.utime(tmp,ns=(m['atime_ns'],m['mtime_ns']))
    os.link(tmp,path,follow_symlinks=False)
    tmp.unlink()
    sync_retained([], [path.parent])
    assert read(path)==body


if __name__=='__main__':
    allocation_check(select_allocation(F,'phase83'))
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU,(60,60))
    resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,)*2)
    if sys.argv[1:]==['retain']:
        retire()
    else:
        assert len(sys.argv)==3 and sys.argv[1]=='restore'
        restore(int(sys.argv[2]))
