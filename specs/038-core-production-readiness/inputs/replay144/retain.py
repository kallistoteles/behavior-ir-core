"""Losslessly retire closed build products to admit the paired Core build."""
import gzip
import json
import os
from pathlib import Path
import resource
import stat
import sys
R=Path('/data/repos/behavior-ir-core-033')
F=R/'specs/038-core-production-readiness'
E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import footprints,observe,admit
from admission_native081 import checked_file
from retention_io068 import sync_retained

MIB=1024**2
root=4*1024**3
RAM=Path('/dev/shm')
def active_ram():
    old=('129-typed','129-typed-checked','129-typed-resumed','129-endpoint-checked','130-replay','131-commit',
         '132-content','132-content-retry','133-recovery','134-journal-fault','136-codec-red','136-codec-green','137-recovery','138-recovery')
    paths=[RAM/f'behavior-core{n}-{os.getuid()}' for n in old]
    paths += [RAM/n for n in ('core038-transition138-first','core038-transition138-source','core038-transition138-check',
              'core038-transition139-handoff','core038-transition139-handoff-retry','core038-transition139-integration',
              'core038-transition139-tests','core038-transition139-tests-retry','core038-transition139-tests-scoped',
              'core038-transition140-inputs','core038-transition140-inputs-retry','core038-transition140-comparison',
              'core038-transition140-comparison-retry','core038-endpoint141-inputs','core038-endpoint141-custody',
              'core038-endpoint141','core038-endpoint141-run','core038-endpoint142-inputs','core038-endpoint142',
              'core038-endpoint142-trace','core038-endpoint142-eio','core038-endpoint143-custody',
              'core038-endpoint143-inputs','core038-endpoint143-codecs','core038-endpoint143-replay-candidate',
              'core038-replay144-inputs','core038-replay144-custody')]
    return {p.name:p for p in paths if guarded(p).exists()}

def main():
    assert not guarded(P/'active-tree.json').exists()
    allocation=select_allocation(F,'phase116')
    p,d=select_profile(F,'core-work10g75-root6g-data3792-active')
    g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=allocation)
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
    for kind,bound in [(resource.RLIMIT_AS,1024*MIB),(resource.RLIMIT_CPU,90),(resource.RLIMIT_CORE,0),
                       (resource.RLIMIT_FSIZE,32*MIB)]:
        resource.setrlimit(kind,(bound,bound))
    usage,free=observe(g)
    scopes=active_ram()
    treated={**usage,'temporary':usage['temporary']+sum(footprints(scopes).values())}
    growth=6*MIB
    admit({**g.limits,'root_admission_bytes':root},treated,free,temporary_growth=growth)
    w=guarded(RAM/'core038-replay144-custody')
    w.mkdir(mode=0o700)
    selection=[
       ('143',RAM/'core038-endpoint143-codecs/result.json',('binary',),'probe'),
       ('136',E/'codec136-green/result.json',('artifacts','guard_store'),'libbehavior_store.rlib'),
       ('139',RAM/'core038-transition139-integration/result.json',('compiled_library',),'libbehavior_store.rlib'),
       ('141',RAM/'core038-endpoint141/result.json',('artifacts','behavior_models'),'libbehavior_models.rlib'),
    ]
    rows=[]
    for tag,receipt,keys,leaf in selection:
        allocation_check(allocation)
        pub=E/f'research-status{tag}-publication001.json'
        assert json.loads(read(pub))['branch_head_verified']
        contents=json.loads(read(receipt))
        expected=[0,0,0,1] if tag=='141' else [0]*len(contents['commands'])
        assert [x['exit_code'] for x in contents['commands'].values()]==expected
        assert all(x['group_empty'] and x['stop_reason'] is None for x in contents['commands'].values())
        if tag=='141':
            recovery=json.loads(read(RAM/'core038-endpoint141-run/result.json'))
            assert recovery['status']=='passed' and recovery['subject']==checked_file(receipt,MIB)
        ref=contents
        for key in keys:
            ref=ref[key]
        path=guarded(Path(ref['path']))
        assert path.name==leaf and path.parent in scopes.values()
        assert checked_file(path,32*MIB)==ref
        st=path.lstat()
        assert stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_nlink==1
        raw=read(path)
        payload=gzip.compress(raw,compresslevel=1,mtime=0)
        assert len(payload)+65536<min(growth,len(raw))
        dest=w/f'{tag}.gz'
        with dest.open('xb') as out:
            out.write(payload)
        assert gzip.decompress(read(dest))==raw
        row=dict(tag=tag,original=ref,archive=checked_file(dest,growth),
                 build=checked_file(receipt,MIB),publication=checked_file(pub,MIB),
                 mode=stat.S_IMODE(st.st_mode),uid=st.st_uid,gid=st.st_gid,
                 dev=st.st_dev,inode=st.st_ino,atime_ns=st.st_atime_ns,mtime_ns=st.st_mtime_ns)
        ledger=w/f'{tag}.json'
        ledger.write_text(json.dumps(row,indent=2)+'\n')
        sync_retained([dest,ledger],[w])
        assert (path.lstat().st_dev,path.lstat().st_ino)==(st.st_dev,st.st_ino)
        assert checked_file(path,32*MIB)==ref
        path.unlink()
        sync_retained([],[path.parent])
        assert not path.exists()
        rows.append(row)
    report=w/'result.json'
    report.write_text(json.dumps(dict(format='core038.replay144-closed-build-custody.v1',items=rows,
          exact_bytes_retained=True,retired_bytes=sum(x['original']['bytes'] for x in rows),
          archive_bytes=sum(x['archive']['bytes'] for x in rows),whole_product_complete=False),indent=2)+'\n')
    sync_retained([report],[w])
    print(read(report).decode(),flush=True)
if __name__=='__main__':
    main()
