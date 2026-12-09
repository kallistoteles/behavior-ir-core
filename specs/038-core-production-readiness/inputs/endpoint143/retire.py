"""Retire closed payload copies after exact comparison with retained original files."""
import json
import os
from pathlib import Path
import stat
import sys
R=Path('/data/repos/behavior-ir-core-033')
F=R/'specs/038-core-production-readiness'
E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from admission_native081 import checked_file
from retention_io068 import sync_retained

MIB=1024**2
assert not guarded(P/'active-tree.json').exists()
allocation_check(select_allocation(F,'phase111'))
old=P/'tmp/endpoint128-profile-filtered'
expected={x['name']:x for x in json.loads(read(old/'result.json'))['non_timing_products']}
assert len(expected)==22
closed={
    '/dev/shm/core038-endpoint141-run/result.json':
        [Path('/dev/shm/core038-endpoint141-run/products')/mode for mode in ('raw','handoff')],
    '/dev/shm/core038-endpoint142/result.json':
        [P/'tmp/endpoint142-ext4-products'/mode for mode in ('raw','handoff')],
    '/dev/shm/core038-endpoint142-trace/result.json':
        [P/'tmp/endpoint142-ext4-trace/handoff'],
}
authority=[]
for stage in ('141','142'):
    pub=E/f'research-status{stage}-publication001.json'
    assert json.loads(read(pub))['branch_head_verified']
    authority.append(checked_file(pub,MIB))
for source in closed:
    d=json.loads(read(Path(source)))
    assert d['status']=='passed'
    assert all(c['group_empty'] and c['exit_code']==0 and c['stop_reason'] is None for c in d['commands'].values())
    authority.append(checked_file(Path(source),MIB))
w=guarded(Path('/dev/shm/core038-endpoint143-custody'))
w.mkdir(mode=0o700)
rows=[]
for group in closed.values():
    for work in group:
        for rel,row in sorted(expected.items()):
            sub=Path(rel)
            assert not sub.is_absolute() and not set(sub.parts)&{'..','parameters.bin','compression_prover_key.bin','core.mir','feature-before038.json'}
            # Retain the stable lock inode so a restored journal uses the same lock.
            if sub.name=='writer.lock':
                continue
            original=guarded(old/'products'/sub)
            target=guarded(work/sub)
            pristine=checked_file(original,4*MIB)
            assert pristine['sha256']==row['sha256']
            candidate=checked_file(target,4*MIB)
            assert read(original)==read(target)
            meta=target.lstat()
            assert stat.S_ISREG(meta.st_mode) and meta.st_nlink==1 and meta.st_uid==os.getuid()
            rows.append(dict(original=pristine,copy=candidate,inode=meta.st_ino,dev=meta.st_dev,
                             uid=meta.st_uid,gid=meta.st_gid,mode=stat.S_IMODE(meta.st_mode),
                             atime_ns=meta.st_atime_ns,mtime_ns=meta.st_mtime_ns))
assert len(rows) in (105,110)
plan=w/'plan.json'
plan.write_text(json.dumps(dict(authority=authority,controller=checked_file(Path(__file__),MIB),
                                copies=rows),indent=2)+'\n')
sync_retained([plan],[w])
for row in rows:
    target=guarded(Path(row['copy']['path']))
    meta=target.lstat()
    assert (meta.st_dev,meta.st_ino)==(row['dev'],row['inode'])
    assert checked_file(target,4*MIB)==row['copy']
    assert read(target)==read(Path(row['original']['path']))
    target.unlink()
sync_retained([], {Path(x['copy']['path']).parent for x in rows})
assert all(not Path(x['copy']['path']).exists() for x in rows)
report=w/'result.json'
report.write_text(json.dumps(dict(format='core038.endpoint143-payload-retirement.v1',
                                  files=len(rows), bytes=sum(x['copy']['bytes'] for x in rows),
                                  plan=checked_file(plan,MIB),
                                  exact_restore='Copy the original bytes under the recorded owned path, mode and metadata, then verify the recorded hash before reopen.',
                                  whole_product_complete=False),indent=2)+'\n')
sync_retained([report],[w])
print(report.read_text(),flush=True)
