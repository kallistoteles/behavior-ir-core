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
import run
import publication074_followup as pub

assert not guarded(P/'active-tree.json').exists()
allocation_check(run.select_allocation(F,'phase46'))
resource.setrlimit(resource.RLIMIT_CPU,(240,240));resource.setrlimit(resource.RLIMIT_AS,(8*1024**3,8*1024**3));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
require_closed(json.loads(read(F/'evidence/complete-endpoint074-public-check001/receipt.json')),
               json.loads(read(F/'evidence/complete-endpoint074-public-check001-source-after.json')),{0})
sha=lambda b:hashlib.sha256(b).hexdigest()
base='e69977f90d35520b616f95e41e72a301a0fe9f98'
assert pub.git(['rev-parse','HEAD']).decode().strip()==base
stage=guarded(P/'complete-index-reserve074followup001');stage.mkdir(mode=0o700,exist_ok=False)
guarded(stage/'controller.py').write_bytes(read(Path(__file__)))
def action(mode):
    sys.argv=[str(F/'inputs/publication074.py'),mode,'001'];pub.main()
action('prepare')
plan=json.loads(read(P/'complete-publication-index074followup001/plan.json'))
updates={row['path'] for row in plan['updates']}
rows=[];selected=set()
prior=json.loads(read(P/'admission-index-reserve073001/plan.json'))
for old in prior['rows']:
    path=guarded(Path(old['path']));relative=str(path.relative_to(R))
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
    if (name in selected or name in updates or any(n in ['parameters.bin','compression_prover_key.bin','cleanup126-rlibs'] for n in parts)
        or '3c84244afc5e1a4f' in name):continue
    size=int(header.split()[3])
    if size>=200_000:candidates.append((size,name,header.split()[2]))
added=0
for size,name,blob in sorted(candidates,reverse=True):
    if added>=9*1024**2:break
    path=guarded(R/name);info=path.lstat();raw=read(path)
    assert len(raw)==size and hashlib.sha1(b'blob '+str(size).encode()+b'\0'+raw).hexdigest()==blob
    assert stat.S_ISREG(info.st_mode) and info.st_uid==os.getuid() and info.st_nlink==1
    copy=guarded(stage/(str(len(rows))+'.bin'))
    with copy.open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
    assert read(copy)==raw
    rows.append(dict(path=str(path),copy=str(copy),bytes=size,sha256=sha(raw),mode=stat.S_IMODE(info.st_mode),uid=info.st_uid,gid=info.st_gid,mtime_ns=info.st_mtime_ns,atime_ns=info.st_atime_ns,inode=info.st_ino))
    selected.add(name);added+=size
assert added>=9*1024**2
reserve=dict(base=base,rows=rows,bytes=sum(row['bytes'] for row in rows),scope='Only unchanged committed owned evidence. Protected cleanup126 archive and QA/probe excluded. Full bytes/metadata restored before commit; no user staging contents published.')
guarded(stage/'plan.json').write_text(json.dumps(reserve,indent=2)+'\n')
fd=os.open(stage,os.O_RDONLY|os.O_DIRECTORY)
try:os.fsync(fd)
finally:os.close(fd)
removed=[]
try:
    for row in rows:
        path=guarded(Path(row['path']));raw=read(path)
        assert (len(raw),sha(raw),path.lstat().st_ino)==(row['bytes'],row['sha256'],row['inode'])
        path.unlink();removed.append(row)
    action('stage')
finally:
    for row in removed:
        path=guarded(Path(row['path']));assert not path.exists();raw=read(Path(row['copy']))
        assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
        with path.open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
        os.chmod(path,row['mode']);os.chown(path,row['uid'],row['gid'])
        assert read(path)==raw
        os.utime(path,ns=(row['atime_ns'],row['mtime_ns']))
    assert pub.nonowned()==plan['nonowned_staging']
    guarded(stage/'result.json').write_text(json.dumps(dict(files_restored=len(removed),all_original_paths_and_bytes_restored=len(removed)==len(rows),unrelated_staging_preserved=True))+'\n')
assert len(removed)==len(rows)
action('commit');action('push')
print('COMPLETE074_PUBLISHED_WITH_ALL_TEMPORARY_ORIGINALS_RESTORED',flush=True)
