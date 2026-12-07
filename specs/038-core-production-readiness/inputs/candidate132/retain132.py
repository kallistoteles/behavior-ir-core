"""Preserve the exact borrowed-candidate binaries from the bounded tmpfs build."""
import hashlib
import json
import os
from pathlib import Path
import resource
import sys
import tarfile

R=Path('/data/repos/behavior-ir-core-033')
F=R/'specs/038-core-production-readiness'
E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'), str(F/'inputs')]
from runner import read,guarded,allocation_check,GateRunner37
from run import select_profile,select_allocation
from guarded_storage079 import observe,admit
from admission_native081 import checked_file
from retention_io068 import sync_retained

MIB=1024**2
assert not guarded(P/'active-tree.json').exists()
allocation=select_allocation(F,'phase83')
allocation_check(allocation)
profile,profile_sha=select_profile(F,'core-work10g75-root6g-data3792-active')
g=GateRunner37(profile_path=profile,expected_sha=profile_sha,allocation_path=allocation)
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
resource.setrlimit(resource.RLIMIT_CPU,(100,100))
resource.setrlimit(resource.RLIMIT_AS,(512*MIB,)*2)
resource.setrlimit(resource.RLIMIT_FSIZE,(20*MIB,)*2)
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
usage,free=observe(g)
source=E/'candidate132-content-retry/result.json'
result=json.loads(read(source))
assert result['source_unchanged'] and result['exact_unchanged_products']==22
assert all(row['comparison']['complete_observations_equal'] for row in result['probe_results'])
assert result['restarted']['no_append'] and result['restarted']['exact_original_response']
assert all(c['exit_code']==0 and c['group_empty'] and c['stop_reason'] is None for c in result['commands'].values())
members=result['built_artifacts']
assert set(members)=={'behavior_store','behavior_engine','behavior_models','candidate_endpoint079',
                      'probe_store_original','probe_store_candidate','probe'}
from guarded_storage079 import footprints
root=guarded(Path('/dev/shm')/f'behavior-core132-content-retry-{os.getuid()}')
ram=[root,guarded(Path('/dev/shm')/f'behavior-core132-content-{os.getuid()}'),
     guarded(Path('/dev/shm')/f'behavior-core131-commit-{os.getuid()}'),
     guarded(Path('/dev/shm')/f'behavior-core130-replay-{os.getuid()}')]
ram.extend(guarded(Path('/dev/shm')/f'behavior-core129-{tag}-{os.getuid()}')
           for tag in ('typed','typed-checked','typed-resumed','endpoint-checked'))
assert all(Path(ref['path']).parent==root for ref in members.values())
used_ram=sum(footprints({f'i{i}':p for i,p in enumerate(ram) if p.exists()}).values())
growth=dict(temporary_growth=20*MIB,evidence_growth=64*1024,data_growth=64*1024)
admit(g.limits,{**usage,'temporary':usage['temporary']+used_ram},free,**growth)
w=guarded(P/'tmp/custody-borrowed-candidate132')
w.mkdir(mode=0o700)
archive=w/'binaries.tar.xz'
with tarfile.open(archive,mode='x:xz',preset=3) as bundle:
    for label,ref in sorted(members.items()):
        path=guarded(Path(ref['path']))
        assert checked_file(path,32*MIB)==ref
        bundle.add(path,arcname=label,recursive=False)
with tarfile.open(archive,mode='r:xz') as bundle:
    assert {m.name for m in bundle.getmembers()}==set(members)
    for member in bundle.getmembers():
        expected=members[member.name]
        assert member.isfile() and member.size==expected['bytes']
        stream=bundle.extractfile(member)
        assert stream is not None
        h=hashlib.sha256()
        for block in iter(lambda:stream.read(65536),b''):
            h.update(block)
        assert h.hexdigest()==expected['sha256']
        assert checked_file(Path(expected['path']),32*MIB)==expected
assert archive.stat().st_size<20*MIB
assert allocation_check(allocation) is None or allocation.exists()
record=dict(format='core038.borrowed-candidate132-native-custody.v1',endpoint=checked_file(source,MIB),
            archive=checked_file(archive,20*MIB),members=members,prior_tmpfs_app_bytes=used_ram,
            exact_payloads_verified=True,scope='Additional durable native artifact archive. The active tmpfs originals are unchanged.')
path=w/'result.json'
path.write_text(json.dumps(record,indent=2)+'\n')
sync_retained([archive,path],{w,w.parent})
print(json.dumps(dict(archive_bytes=record['archive']['bytes'],members=len(members))))
