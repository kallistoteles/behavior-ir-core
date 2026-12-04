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
import run
import publication075 as pub

assert not guarded(P/'active-tree.json').exists()
allocation_check(run.select_allocation(F,'phase49'))
resource.setrlimit(resource.RLIMIT_CPU,(240,240));resource.setrlimit(resource.RLIMIT_AS,(8*1024**3,8*1024**3));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
require_closed(json.loads(read(F/'evidence/record075-public-check001/receipt.json')),
               json.loads(read(F/'evidence/record075-public-check001-source-after.json')),{0})
sha=lambda b:hashlib.sha256(b).hexdigest()
base='4917d55b450437ab7e0d99ee743eb690f2933f31'
assert pub.git(['rev-parse','HEAD']).decode().strip()==base
stage=guarded(P/'record-index-reserve075001');stage.mkdir(mode=0o700,exist_ok=False)
guarded(stage/'controller.py').write_bytes(read(Path(__file__)))
def action(mode):
    sys.argv=[str(F/'inputs/publication075.py'),mode,'001'];pub.main()
action('prepare')
plan=json.loads(read(P/'record-publication-index075001/plan.json'))
updates={row['path'] for row in plan['updates']}
rows=[];selected=set()
prior=json.loads(read(P/'admission-index-reserve073001/plan.json'))
for old in prior['rows']:
    old_name=old['path']
    if any(n in ['parameters.bin','compression_prover_key.bin'] or n.startswith('cleanup126') for n in Path(old_name).parts) or '3c84244afc5e1a4f' in old_name:continue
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
    if (name in selected or name in updates or any(n in ['parameters.bin','compression_prover_key.bin'] or n.startswith('cleanup126') for n in parts)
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
sync_retained([stage/'plan.json',stage/'controller.py']+[guarded(Path(row['copy'])) for row in rows],
              sorted({stage,stage.parent}|{guarded(Path(row['copy'])).parent for row in rows},key=str))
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
    sync_retained([guarded(Path(row['path'])) for row in removed],
                  sorted({guarded(Path(row['path'])).parent for row in removed},key=str))
    assert pub.nonowned()==plan['nonowned_staging']
    result_path=guarded(stage/'result.json')
    result_path.write_text(json.dumps(dict(files_restored=len(removed),all_original_paths_and_bytes_restored=len(removed)==len(rows),unrelated_staging_preserved=True))+'\n')
    sync_retained([result_path],[stage,stage.parent])
assert len(removed)==len(rows)
action('commit');action('push')
print('RECORD075_PUBLISHED_WITH_ALL_TEMPORARY_ORIGINALS_RESTORED',flush=True)
