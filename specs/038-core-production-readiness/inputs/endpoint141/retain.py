"""Reclaim three closed executables after verifying exact restorable copies."""
import gzip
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
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,GateRunner37,allocation_check
from run import select_profile,select_allocation
from guarded_storage079 import footprints,observe,admit
from admission_native081 import checked_file
from retention_io068 import sync_retained

MIB=1024**2
root=4*1024**3
assert len(sys.argv)==1
assert not guarded(P/'active-tree.json').exists()
allocation=select_allocation(F,'phase111')
p,d=select_profile(F,'core-work10g75-root6g-data3792-active')
g=GateRunner37(profile_path=p,expected_sha=d,allocation_path=allocation)
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
for kind,bound in [(resource.RLIMIT_AS,1024*MIB),(resource.RLIMIT_CPU,90),(resource.RLIMIT_CORE,0),
                   (resource.RLIMIT_FSIZE,32*MIB)]:
    resource.setrlimit(kind,(bound,bound))
known=('129-typed','129-typed-checked','129-typed-resumed','129-endpoint-checked','130-replay','131-commit',
       '132-content','132-content-retry','133-recovery','134-journal-fault','136-codec-red','136-codec-green','137-recovery','138-recovery')
roots=[Path('/dev/shm')/f'behavior-core{n}-{os.getuid()}' for n in known]
roots += [Path('/dev/shm')/n for n in ('core038-transition138-first','core038-transition138-source','core038-transition138-check',
    'core038-transition139-handoff','core038-transition139-handoff-retry','core038-transition139-integration',
    'core038-transition139-tests','core038-transition139-tests-retry','core038-transition139-tests-scoped',
    'core038-transition140-inputs','core038-transition140-inputs-retry','core038-transition140-comparison',
    'core038-transition140-comparison-retry','core038-endpoint141-inputs')]
usage,free=observe(g)
charged={**usage,'temporary':usage['temporary']+sum(footprints({r.name:r for r in roots if guarded(r).exists()}).values())}
admit({**g.limits,'root_admission_bytes':root},charged,free,temporary_growth=12*MIB)
w=guarded(Path('/dev/shm/core038-endpoint141-custody'))
w.mkdir(mode=0o700)
receipt_names={
    '139':Path('/dev/shm/core038-transition139-integration/result.json'),
    '140':Path('/dev/shm/core038-transition140-comparison-retry/result.json'),
    '133':E/'recovery133/result.json',
}
custody_path=P/'tmp/custody-journal134-release-fault/result.json'
custody=json.loads(read(custody_path))
arc=guarded(Path(custody['archive']['path']))
assert arc.parent==custody_path.parent
assert custody['exact_payloads_verified'] and checked_file(arc,26*MIB)==custody['archive']
items={}
for name,receipt in receipt_names.items():
    record=json.loads(read(receipt))
    assert all(v['group_empty'] and v['exit_code']==0 and v['stop_reason'] is None for v in record['commands'].values())
    if name=='139':
        assert record['status']=='passed' and json.loads(read(E/'research-status139-publication001.json'))['branch_head_verified']
        ref=record['integration_binary']
    elif name=='140':
        assert record['status']=='passed' and json.loads(read(E/'research-status140-publication001.json'))['branch_head_verified']
        ref=record['binary']
    else:
        assert record['exact_unchanged_products']==22 and record['source_unchanged']
        assert custody['receipts']['133']==checked_file(receipt,MIB)
        ref=record['built_artifacts']['candidate_endpoint079']
    path=guarded(Path(ref['path']))
    assert path.parent in roots and path.name in {'journal_backend','compare','endpoint'}
    assert checked_file(path,32*MIB)==ref
    st=path.lstat()
    assert stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==os.getuid()
    raw=read(path)
    if name=='133':
        key='133/candidate_endpoint079'
        assert custody['members'][key]['ref']==ref
        with tarfile.open(arc,'r:xz') as pack:
            node=pack.getmember(key)
            assert node.isfile() and node.size==len(raw)<32*MIB
            stream=pack.extractfile(node)
            assert stream is not None and stream.read(node.size+1)==raw
        source=dict(archive=custody['archive'],member=key)
    else:
        dest=guarded(w/(name+'.binary.gz'))
        with dest.open('xb') as out:
            out.write(gzip.compress(raw,compresslevel=1,mtime=0))
        assert gzip.decompress(read(dest))==raw
        source=dict(archive=checked_file(dest,12*MIB),member=None)
    items[name]=dict(ref=ref,source=source,receipt=checked_file(receipt,MIB),
        mode=stat.S_IMODE(st.st_mode),uid=st.st_uid,gid=st.st_gid,inode=st.st_ino,dev=st.st_dev,
        atime_ns=st.st_atime_ns,mtime_ns=st.st_mtime_ns)
    assert footprints({'custody':w})['custody']<12*MIB
ledger=w/'plan.json'
ledger.write_text(json.dumps(dict(items=items,charged=charged,free=free),indent=2)+'\n')
sync_retained([ledger,w/'139.binary.gz',w/'140.binary.gz'],[w])
for row in items.values():
    path=Path(row['ref']['path'])
    st=path.lstat()
    assert (st.st_dev,st.st_ino)==(row['dev'],row['inode'])
    assert checked_file(path,32*MIB)==row['ref']
    path.unlink()
sync_retained([], {Path(row['ref']['path']).parent for row in items.values()})
assert all(not Path(row['ref']['path']).exists() for row in items.values())
result=w/'result.json'
retired=sum(row['ref']['bytes'] for row in items.values())
result.write_text(json.dumps(dict(format='core038.endpoint141-closed-custody.v1',items=items,
    retired_bytes=retired,additional_archive_bytes=footprints({'custody':w})['custody'],
    before_plan=checked_file(ledger,MIB),
    restoration='Read exact gzip or named verified tar member, verify SHA-256 and length, restore mode and original ownership/location in an admitted scope.',
    whole_product_complete=False),indent=2)+'\n')
sync_retained([result],[w])
print(retired, 'closed executable bytes retired')
