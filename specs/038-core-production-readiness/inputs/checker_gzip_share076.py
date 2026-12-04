"""Share three byte-identical retained executable encodings without dropping any path."""
import gzip,hashlib,json,os,resource,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from cache_checker_preserve import digest
from retention_io068 import sync_retained
from run import select_allocation
assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase49'))
resource.setrlimit(resource.RLIMIT_CPU,(120,120));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
stage=guarded(P/'checker-preservation-eval052001')
expected='7fdfecc03588db92cc87c8c2059f73318feaf917243442e7b5c556ec008d7e8f'
rows=[]
for name in ['eval052proof002.gz','eval052benign001.gz','eval052wrongroot001.gz']:
 path=guarded(stage/name);s=path.lstat()
 assert stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1 and s.st_size==40856832
 with path.open('rb') as stream:assert digest(stream)==(s.st_size,expected)
 rows.append(dict(path=str(path),bytes=s.st_size,sha256=expected,mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,inode=s.st_ino,device=s.st_dev,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns))
anchor=guarded(Path(rows[0]['path']));identity=tuple(rows[0][k] for k in ['mode','uid','gid'])
assert all(tuple(r[k] for k in ['mode','uid','gid'])==identity for r in rows)
for row in rows[1:]:
 with anchor.open('rb') as a,guarded(Path(row['path'])).open('rb') as b:
  total=0
  while left:=a.read(65536):
   assert left==b.read(65536);total+=len(left);assert total<=512*1024**2
  assert not b.read(1) and total==row['bytes']
with gzip.open(anchor,'rb') as stream:assert digest(stream)==(119778536,'67cc9935885df98a1da699db3fa39f6a136c3e50289560e5f37d40b4e0bff733')
plan=dict(format='core038.closed-checker-gzip-sharing076.v1',rows=rows,anchor=str(anchor),controller_sha256=hashlib.sha256(read(Path(__file__))).hexdigest(),read_bound='Explicit encoded-executable512MiB streaming bound,64KiB chunks; generic32MiB reads unchanged.',restoration='All three complete gzip paths/bytes/modes/owners remain. Retained encodings are immutable. Before independent mutation or timestamp-sensitive consumers make independent complete copies and restore each recorded timestamp. Original success/failure outcomes are unchanged.',validation_acceptance=False)
plan_path=E/'checker-gzip-sharing-076-plan.json'
with plan_path.open('x') as out:out.write(json.dumps(plan,indent=2)+'\n')
sync_retained([plan_path,F/'inputs/checker_gzip_share076.py',anchor,stage/'plan.json',stage/'result.json'],[E,F/'inputs',stage,stage.parent])
for row in rows[1:]:
 path=guarded(Path(row['path']));s=path.lstat();assert (s.st_ino,s.st_dev,s.st_nlink)==(row['inode'],row['device'],1)
 temporary=guarded(stage/'.gzip-share076.tmp');assert not temporary.exists();os.link(anchor,temporary);sync_retained([],[stage]);os.replace(temporary,path);sync_retained([],[stage])
s=anchor.lstat()
for row in rows:
 t=guarded(Path(row['path'])).lstat();assert (t.st_ino,t.st_dev,t.st_nlink,t.st_size)==(s.st_ino,s.st_dev,3,40856832)
 assert (stat.S_IMODE(t.st_mode),t.st_uid,t.st_gid)==identity
result=dict(format=plan['format'],raw_gzip_paths_preserved=3,unique_bytes_reclaimed=81713664,all_raw_paths_bytes_modes_owners_preserved=True,validation_acceptance=False)
out=E/'checker-gzip-sharing-076-result.json';out.write_text(json.dumps(result,indent=2)+'\n');sync_retained([out],[E]);print(json.dumps(result))
