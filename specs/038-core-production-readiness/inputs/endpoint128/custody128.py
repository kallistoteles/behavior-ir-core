"""Preserve exact 127 product copies with one kept copy and restoration metadata."""
import hashlib
import json
import os
from pathlib import Path
import resource
import stat
import sys

R = Path('/data/repos/behavior-ir-core-033')
F = R/'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
V = F/'evidence/private-custody-128'
FORBIDDEN = {'parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'}
sys.path[:0] = [str(R/'experiments/kernel037'), str(F/'inputs')]
from runner import guarded, read, allocation_check
from run import select_allocation
from retention_io068 import sync_retained


def rooted(run, name):
    rel = Path(name)
    assert not rel.is_absolute() and '..' not in rel.parts and not (set(rel.parts) & FORBIDDEN)
    assert run in {'baseline','trace','trace-confirmed'}
    return guarded(P/'tmp'/f'endpoint127-{run}'/'products'/rel)


def contents(path, expected):
    info = path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME), 'rb') as stream:
        raw = stream.read(8*1024**2 + 1)
    assert 0 <= expected['bytes'] <= 8*1024**2
    assert len(raw) == info.st_size == expected['bytes']
    assert hashlib.sha256(raw).hexdigest() == expected['sha256']
    return info, raw


def receipt(run):
    p = guarded(P/'tmp'/f'endpoint127-{run}'/'result.json')
    q = json.loads(read(p))
    assert q['source_unchanged'] and q['recovery']['no_append'] and q['recovery']['exact_original_response']
    assert all(c['exit_code']==0 and c['group_empty'] and c['stop_reason'] is None for c in q['commands'].values())
    assert len(q['non_timing_products']) == 22
    return q['non_timing_products']


def reserve(path, margin, floor):
    usage = os.statvfs(path)
    assert usage.f_bavail * usage.f_frsize >= floor+margin


def save(path, value):
    with path.open('x') as out:
        json.dump(value,out,indent=2)
        out.write('\n')
        out.flush()
        os.fsync(out.fileno())
    sync_retained([path], [path.parent])


def retain():
    reserve(R, 256*1024, 3792*1024**2)
    original = receipt('trace-confirmed')
    records = []
    for run in ('baseline','trace'):
        assert receipt(run) == original
        for row in original:
            source = rooted(run,row['name'])
            keeper = rooted('trace-confirmed',row['name'])
            meta, losing = contents(source,row)
            keeper_meta, retained = contents(keeper,row)
            assert meta.st_ino != keeper_meta.st_ino and meta.st_nlink == 1 and losing == retained
            records.append(dict(row,run=run,source=str(source),keeper=str(keeper),
                                mode=stat.S_IMODE(meta.st_mode),uid=meta.st_uid,gid=meta.st_gid,
                                atime_ns=meta.st_atime_ns,mtime_ns=meta.st_mtime_ns,
                                inode=meta.st_ino,device=meta.st_dev))
    V.mkdir(mode=0o700)
    save(V/'restore-map.json',records)
    for row in records:
        source = rooted(row['run'],row['name'])
        keeper = rooted('trace-confirmed',row['name'])
        meta, losing = contents(source,row)
        _, retained = contents(keeper,row)
        assert (meta.st_dev,meta.st_ino,meta.st_mtime_ns)==(row['device'],row['inode'],row['mtime_ns'])
        assert meta.st_nlink==1 and losing==retained
        source.unlink()
    sync_retained([], {rooted(row['run'],row['name']).parent for row in records})
    assert all(not rooted(row['run'],row['name']).exists() for row in records)
    result = dict(retired_files=len(records),kept_copy='endpoint127-trace-confirmed',
                  reclaimed_apparent_bytes=sum(row['bytes'] for row in records),
                  map_sha256=hashlib.sha256(read(V/'restore-map.json')).hexdigest(),
                  scope='Exact non-timing file payloads retained under the verified third run; preserve the keeper. The stopped profile logs are outside this action.')
    save(V/'result.json',result)
    print(json.dumps(result))


def restore(run):
    rows = json.loads(read(V/'restore-map.json'))
    result = json.loads(read(V/'result.json'))
    assert hashlib.sha256(read(V/'restore-map.json')).hexdigest()==result['map_sha256']
    selected = [row for row in rows if row['run']==run]
    assert len(selected)==22
    reserve(P,sum(row['bytes'] for row in selected)+64*1024,6*1024**3)
    for row in selected:
        source = rooted(run,row['name'])
        retained = rooted('trace-confirmed',row['name'])
        assert not source.exists()
        _, raw = contents(retained,row)
        tmp = guarded(source.with_name(source.name+'.restore128'))
        with tmp.open('xb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        tmp.chmod(row['mode'])
        os.chown(tmp,row['uid'],row['gid'])
        os.utime(tmp,ns=(row['atime_ns'],row['mtime_ns']))
        os.link(tmp,source,follow_symlinks=False)
        tmp.unlink()
        contents(source,row)
        sync_retained([], [source.parent])


if __name__ == '__main__':
    assert not guarded(P/'active-tree.json').exists()
    allocation_check(select_allocation(F,'phase83'))
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU,(30,30))
    resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,)*2)
    if sys.argv[1:] == ['retain']:
        retain()
    else:
        assert len(sys.argv)==3 and sys.argv[1]=='restore' and sys.argv[2] in {'baseline','trace'}
        restore(sys.argv[2])
