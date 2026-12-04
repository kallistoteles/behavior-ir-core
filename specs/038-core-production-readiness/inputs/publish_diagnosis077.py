"""Publish the completed diagnostic with cached Git operations and restored originals."""
import hashlib
import json
import os
from pathlib import Path
import resource
import stat
import sys

R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from phase_profile_logic import require_closed
from retention_io068 import sync_retained
from publication_restore077 import restore_reserve
import run
import publication077 as pub

assert not guarded(P/'active-tree.json').exists()
allocation_check(run.select_allocation(F,'phase52'))
resource.setrlimit(resource.RLIMIT_CPU,(240,240));resource.setrlimit(resource.RLIMIT_AS,(8*1024**3,8*1024**3));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
assert json.loads(read(F/'evidence/commit-diagnosis-public-validation-077.json'))['public_only_reconstruction'] is True
assert json.loads(read(F/'evidence/commit-diagnosis-public-controls-077-002.json'))['green_tests']==4
sha=lambda b:hashlib.sha256(b).hexdigest()
base='69477c371f01c26fb270249b267bf6403d982f2f'
assert pub.git(['rev-parse','HEAD']).decode().strip()==base
stage=guarded(P/'diagnosis-index-reserve077001');stage.mkdir(mode=0o700,exist_ok=False)
guarded(stage/'controller.py').write_bytes(read(Path(__file__)))
def action(mode):
    sys.argv=[str(F/'inputs/publication077.py'),mode,'001'];pub.main()
action('prepare')
plan=json.loads(read(P/'diagnosis-publication-index077001/plan.json'))
updates={row['path'] for row in plan['updates']}
quality=json.loads(read(F/'evidence/current-native-quality-021.json'))
updates.update(str((F/'evidence'/name).relative_to(R)) for name in ['current-native-quality-021.json',quality['files_manifest']['path']])
rows=[];selected=set()
prior=json.loads(read(P/'record-index-reserve076003/plan.json'))
for old in prior['rows']:
    old_name=old['path']
    if any(n in ['parameters.bin','compression_prover_key.bin','core.mir'] or n.startswith('cleanup126') for n in Path(old_name).parts) or '3c84244afc5e1a4f' in old_name:continue
    path=guarded(Path(old_name));relative=str(path.relative_to(R))
    if relative in updates:continue
    if not path.exists():
        assert relative not in pub.tree_rows(base)
        continue
    raw=read(path);copy=guarded(Path(old['copy']));assert raw==read(copy)
    info=path.lstat();assert stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid() and info.st_nlink==1
    rows.append(dict(path=str(path),copy=str(copy),bytes=len(raw),sha256=sha(raw),mode=stat.S_IMODE(info.st_mode),uid=info.st_uid,gid=info.st_gid,mtime_ns=info.st_mtime_ns,atime_ns=info.st_atime_ns,inode=info.st_ino))
    selected.add(relative)
candidates=[]
for line in pub.git(['ls-tree','-r','-l',base,'--',str((F/'evidence').relative_to(R))]).decode().splitlines():
    header,name=line.split('\t',1);parts=Path(name).parts
    if (name in selected or name in updates or any(n in ['parameters.bin','compression_prover_key.bin','core.mir'] or n.startswith('cleanup126') for n in parts)
        or '3c84244afc5e1a4f' in name):continue
    size=int(header.split()[3])
    if size>=50_000:
        candidate=guarded(R/name)
        if candidate.exists() and candidate.lstat().st_nlink==1:candidates.append((size,name,header.split()[2]))
from publication_pack077 import PACK_LIMIT
# Affordability estimate; stage derives and checks the exact target index before installation.
index_upper=plan['original_index_bytes']+sum(88+len(row['path'].encode()) for row in plan['updates'] if row['mode']!='0')+65536
transient=index_upper+PACK_LIMIT+65536
v=os.statvfs(F);available=v.f_bavail*v.f_frsize
added=0
for size,name,blob in sorted(candidates,reverse=True):
    if available+sum(row['bytes'] for row in rows)>=pub.FLOOR+transient:break
    path=guarded(R/name);info=path.lstat();raw=read(path)
    assert len(raw)==size and hashlib.sha1(b'blob '+str(size).encode()+b'\0'+raw).hexdigest()==blob
    assert stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid() and info.st_nlink==1
    copy=guarded(stage/(str(len(rows))+'.bin'))
    with copy.open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    assert read(copy)==raw
    rows.append(dict(path=str(path),copy=str(copy),bytes=size,sha256=sha(raw),mode=stat.S_IMODE(info.st_mode),uid=info.st_uid,gid=info.st_gid,mtime_ns=info.st_mtime_ns,atime_ns=info.st_atime_ns,inode=info.st_ino))
    selected.add(name);added+=size
assert available+sum(row['bytes'] for row in rows)>=pub.FLOOR+transient
for row in rows:
    path=guarded(Path(row['path']));temporary=guarded(path.with_name(path.name+'.publication076-restore'));assert not temporary.exists()
    row['restore_stage']=str(temporary)
reserve=dict(base=base,rows=rows,bytes=sum(row['bytes'] for row in rows),scope='Only unchanged committed owned evidence. Protected cleanup126 archive and QA/probe excluded. Full bytes/metadata restored before commit; no user staging contents published.')
restore_copy=guarded(stage/'restore-controller.py');restore_copy.write_bytes(read(F/'inputs/publication_restore077.py'))
reserve['restore_controller']=dict(path=str(F/'inputs/publication_restore077.py'),copy=str(restore_copy),sha256=sha(read(restore_copy)))
guarded(stage/'plan.json').write_text(json.dumps(reserve,indent=2)+'\n')
fd=os.open(stage,os.O_RDONLY|os.O_DIRECTORY)
try:os.fsync(fd)
finally:os.close(fd)
sync_retained([stage/'plan.json',stage/'controller.py',restore_copy,F/'inputs/publication_restore077.py']+[guarded(Path(row['copy'])) for row in rows],
              sorted({stage,stage.parent}|{guarded(Path(row['copy'])).parent for row in rows},key=str))
removed=[]
try:
    for row in rows:
        path=guarded(Path(row['path']));raw=read(path)
        assert (len(raw),sha(raw),path.lstat().st_ino)==(row['bytes'],row['sha256'],row['inode'])
        path.unlink();removed.append(row)
    action('stage')
finally:
    restore_reserve(removed,stage)
    assert pub.nonowned()==plan['nonowned_staging']
    result_path=guarded(stage/'result.json')
    result_path.write_text(json.dumps(dict(files_restored=len(removed),all_original_paths_and_bytes_restored=len(removed)==len(rows),unrelated_staging_preserved=True))+'\n')
    sync_retained([result_path],[stage,stage.parent])
assert len(removed)==len(rows)
v=os.statvfs(F);assert v.f_bavail*v.f_frsize>=pub.FLOOR+plan['tree_budget']['filesystem_rounded_bytes']+plan['tree_budget']['additional_commit_ref_allowance_bytes']
action('commit')
commit=json.loads(read(P/'diagnosis-publication-index077001/result.json'))['commit']
committed=pub.tree_rows(commit)
current={str(path.relative_to(R)):path for path in pub.walk(F)}
current.update({name:guarded(R/name) for name in pub.NATIVE})
assert current.keys()==committed.keys()
for name,path in current.items():
    raw=read(path);mode='100755' if path.stat().st_mode & 0o111 else '100644'
    assert committed[name]==(mode,hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
for alternate in [False,True]:
    index={}
    for row in pub.git(['ls-files','--stage','-z'],alternate=alternate).split(b'\0'):
        if not row:continue
        header,name=row.split(b'\t',1);name=name.decode()
        if pub.owned(name):
            mode,blob,stage_number=header.decode().split();assert stage_number=='0'
            index[name]=(mode,blob)
    assert index==committed
assert pub.nonowned()==plan['nonowned_staging']
restore_reserve(rows,stage)
verification=dict(commit=commit,owned_paths=len(current),all_owned_bytes_and_modes_match=True,both_logical_indexes_match=True,unrelated_staging_preserved=True,temporary_originals_restored=len(removed),source_manifest=plan['source_manifest'])
result_path=guarded(P/'diagnosis-publication-index077001/final-verification.json')
result_path.write_text(json.dumps(verification,indent=2)+'\n');sync_retained([result_path],[result_path.parent])
action('push')
print('DIAGNOSIS077_PUBLISHED_WITH_ALL_TEMPORARY_ORIGINALS_RESTORED',flush=True)
