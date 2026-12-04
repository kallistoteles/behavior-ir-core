"""Losslessly retain superseded published input tables; keep current/baseline/red tables raw."""
import gzip, hashlib, json, os, resource, stat, sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
from publication073 import git
from retention_io068 import sync_retained
resource.setrlimit(resource.RLIMIT_CPU,(30,30));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
assert not guarded(P/'active-tree.json').exists()
load=lambda p:json.loads(read(guarded(p)))
require_closed(load(E/'canonical-052/receipt.json'),load(E/'canonical-052-source-after.json'),{0})
base='4917d55b450437ab7e0d99ee743eb690f2933f31'
assert git(['rev-parse','HEAD']).decode().strip()==base
keep={load(E/n)['files_manifest']['path'] for n in ['current-native-quality-019.json','current-native-quality-020.json','record075-projection-red001-subject.json','record075-core-all-green002-subject.json']}
tracked=git(['ls-tree','-r','--name-only',base,'--',str(E.relative_to(R))]).decode().splitlines()
names={Path(n).name for n in tracked if Path(n).parent==E.relative_to(R) and Path(n).name.startswith('source-inputs-') and n.endswith('.json')}
sha=lambda b:hashlib.sha256(b).hexdigest()
rows=[]
for name in sorted(names-keep):
 path=guarded(E/name)
 if not path.exists():continue
 s=path.lstat()
 if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or s.st_uid!=os.getuid() or not 200000<=s.st_size<=1024**2:continue
 raw=read(path);assert raw==git(['show',base+':'+str(path.relative_to(R))])
 encoded=gzip.compress(raw,compresslevel=1,mtime=0);assert gzip.decompress(encoded)==raw
 rows.append(dict(path=name,bytes=len(raw),sha256=sha(raw),gzip_path=name+'.gz',gzip_bytes=len(encoded),gzip_sha256=sha(encoded),mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns,inode=s.st_ino,device=s.st_dev))
assert rows
stage=guarded(P/'closed-source-tables075001');stage.mkdir(mode=0o700,exist_ok=False)
plan=dict(format='core038.closed-source-tables-preservation.v1',source_commit=base,rows=rows,kept_raw=sorted(keep),controller_sha256=sha(read(Path(__file__))),restoration='Restore each whole standard gzip to evidence/path with the exact bytes/hash/mode/owner/timestamps before any historical raw-only consumer. Complete raw copies also remain privately and in the exact source Git commit. No historical validation status changes.',validation_acceptance=False)
plan_path=stage/'plan.json';plan_path.write_text(json.dumps(plan,indent=2)+'\n');(stage/'controller.py').write_bytes(read(Path(__file__)))
for row in rows:
 path=guarded(E/row['path']);raw=read(path);encoded=gzip.compress(raw,compresslevel=1,mtime=0)
 target=guarded(E/row['gzip_path']);backup=stage/row['path']
 v=os.statvfs(E);assert v.f_bavail*v.f_frsize-len(encoded)-65536>=4009754624
 for dest,data in [(backup,raw),(target,encoded)]:
  with dest.open('xb') as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
 sync_retained([backup,target,plan_path,stage/'controller.py'],[stage,stage.parent,E])
 assert read(backup)==gzip.decompress(read(target))==read(path)==raw
 s=path.lstat();assert (s.st_ino,s.st_dev,s.st_nlink)==(row['inode'],row['device'],1)
 path.unlink();sync_retained([],[E])
result=dict(plan,all_original_bytes_preserved=True,net_raw_bytes_reclaimed=sum(r['bytes']-r['gzip_bytes'] for r in rows))
out=E/'closed-source-tables-075.json';out.write_text(json.dumps(result,indent=2)+'\n');sync_retained([out],[E])
print(json.dumps(dict(files=len(rows),net_raw_bytes_reclaimed=result['net_raw_bytes_reclaimed'],validation_acceptance=False)))
