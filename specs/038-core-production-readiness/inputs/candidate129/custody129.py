"""Lossless custody of two closed isolated 116 compiler outputs."""
import hashlib
import json
import lzma
import os
from pathlib import Path
import resource
import stat
import sys

R=Path('/data/repos/behavior-ir-core-033')
F=R/'specs/038-core-production-readiness'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
V=F/'evidence/private-custody-129'
W=P/'tmp/decimal-core116/target/release'
EXCLUDED={'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'}
sys.path[:0]=[str(R/'experiments/kernel037'), str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from retention_io068 import sync_retained


def approved(path):
    path=Path(path)
    assert path.is_absolute() and not (set(path.parts)&EXCLUDED)
    assert any(path.is_relative_to(base) for base in (W,V,F/'evidence/private-custody-127'))
    return guarded(path)


def open_raw(path):
    return os.fdopen(os.open(approved(path),os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME),'rb')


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


def packed_identity(path):
    with open_raw(path) as stream:
        return digest(stream,6*1024**2)


def data_floor(path,floor,margin=0):
    fs=os.statvfs(path)
    assert fs.f_bavail*fs.f_frsize>=floor+margin


def save(path,value):
    approved(path)
    with path.open('x') as out:
        json.dump(value,out,indent=2)
        out.write('\n')
        out.flush()
        os.fsync(out.fileno())
    sync_retained([path],[path.parent])


def retain():
    assert not (P/'active-tree.json').exists()
    data_floor(R,3792*1024**2,4*1024**2)
    provenance=json.loads(read(F/'evidence/decimal-core-integration116.json'))
    initial=provenance['initial_attempt']
    wrong=provenance['fresh_wrong_and_scoped']
    for r in (initial,wrong):
        assert r['source_copies_and_baseline_unchanged']
        assert all(c['exit_code']==0 and c['group_empty'] and c['stop_reason'] is None for c in r['commands'].values())
    old=json.loads(read(F/'evidence/private-custody-127/lexical-candidate116.json'))
    assert all(old['payload'][k]==initial['candidate_libraries']['behavior_core'][k] for k in ('bytes','sha256'))
    wrong_ref=wrong['wrong_libraries']['behavior_core']
    assert Path(wrong_ref['path'])==W/'libbehavior_core.rlib'
    wrong_payload={k:wrong_ref[k] for k in ('bytes','sha256')}
    targets=[('lexical-candidate-alias',old['payload'],
              [W/'deps/libbehavior_core-a3b8bec3dbe8598f.rlib'],Path(old['archive'])),
             ('lexical-mutation',wrong_payload,
              [W/'libbehavior_core.rlib',W/'deps/libbehavior_core-2e0af3d52201bcdd.rlib'],None)]
    V.mkdir(mode=0o700)
    summary={}
    for label,payload,paths,archive in targets:
        infos=[approved(path).lstat() for path in paths]
        first=infos[0]
        assert all(stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==len(paths)
                   and (s.st_dev,s.st_ino,s.st_size)==(first.st_dev,first.st_ino,payload['bytes'])
                   for s in infos)
        with open_raw(paths[0]) as stream:
            assert digest(stream,payload['bytes'])==payload
        if archive is None:
            archive=V/f'{label}.rlib.xz'
            with open_raw(paths[0]) as stream, approved(archive).open('xb') as packed:
                with lzma.LZMAFile(packed,mode='wb',preset=3) as out:
                    assert digest(stream,payload['bytes'],out)==payload
                packed.flush()
                os.fsync(packed.fileno())
            sync_retained([archive],[V])
            data_floor(R,3792*1024**2)
        packed=packed_identity(archive)
        if label=='lexical-candidate-alias':
            assert packed==old['packed']
        with open_raw(archive) as source,lzma.LZMAFile(source) as stream:
            assert digest(stream,payload['bytes'])==payload
        manifest=dict(paths=[str(path) for path in paths],archive=str(archive),packed=packed,payload=payload,
                      mode=stat.S_IMODE(first.st_mode),uid=first.st_uid,gid=first.st_gid,
                      atime_ns=first.st_atime_ns,mtime_ns=first.st_mtime_ns)
        save(V/f'{label}.json',manifest)
        for path,prior in zip(paths,infos,strict=True):
            current=approved(path).lstat()
            assert (current.st_dev,current.st_ino,current.st_mtime_ns)==(prior.st_dev,prior.st_ino,prior.st_mtime_ns)
            path.unlink()
        sync_retained([], {path.parent for path in paths})
        save(V/f'{label}-retired.json',dict(paths_absent=all(not path.exists() for path in paths),count=len(paths)))
        summary[label]=manifest
    save(V/'result.json',dict(records=summary,root_apparent_bytes_reclaimed=sum(v['payload']['bytes'] for v in summary.values()),
                             new_compressed_data_bytes=summary['lexical-mutation']['packed']['bytes']))
    print(read(V/'result.json').decode())


def restore(label):
    assert label in {'lexical-candidate-alias','lexical-mutation'}
    m=json.loads(read(V/f'{label}.json'))
    data_floor(P,6*1024**3,m['payload']['bytes']+65536)
    paths=[approved(p) for p in m['paths']]
    assert all(not path.exists() for path in paths)
    archive=approved(m['archive'])
    assert packed_identity(archive)==m['packed']
    tmp=approved(paths[0].with_name(paths[0].name+'.restore129'))
    with open_raw(archive) as packed,lzma.LZMAFile(packed) as stream,tmp.open('xb') as out:
        assert digest(stream,m['payload']['bytes'],out)==m['payload']
        out.flush()
        os.fsync(out.fileno())
    tmp.chmod(m['mode'])
    os.chown(tmp,m['uid'],m['gid'])
    os.utime(tmp,ns=(m['atime_ns'],m['mtime_ns']))
    for path in paths:
        os.link(tmp,path,follow_symlinks=False)
    tmp.unlink()
    sync_retained([], {path.parent for path in paths})
    assert all(path.lstat().st_nlink==len(paths) for path in paths)
    with open_raw(paths[0]) as source:
        assert digest(source,m['payload']['bytes'])==m['payload']


if __name__=='__main__':
    allocation_check(select_allocation(F,'phase83'))
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU,(60,60))
    resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,)*2)
    if sys.argv[1:]==['retain']:
        retain()
    else:
        assert len(sys.argv)==3 and sys.argv[1]=='restore'
        restore(sys.argv[2])
