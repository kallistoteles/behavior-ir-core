"""Share identical closed publication-reserve cache copies; preserve all names and bytes."""
import hashlib,json,os,resource,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from retention_io068 import sync_retained
resource.setrlimit(resource.RLIMIT_CPU,(60,60));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase51'))
assert json.loads(read(P/'record-index-reserve076003/result.json'))['all_original_paths_and_bytes_restored']
a=guarded(P/'record-index-reserve076001');b=guarded(P/'record-index-reserve076003');stage=guarded(P/'closed-publication-copy-sharing076001');stage.mkdir(mode=0o700)
def files(root):
 return [guarded(root/name) for name in sorted(os.listdir(root)) if name.endswith('.bin') and name[:-4].isdigit()]
sha=lambda raw:hashlib.sha256(raw).hexdigest();sources={}
for path in files(b):sources.setdefault(sha(read(path)),path)
rows=[]
for target in files(a):
 raw=read(target);source=sources.get(sha(raw))
 if source is None:continue
 assert read(source)==raw;s=target.lstat();t=source.lstat()
 assert stat.S_ISREG(s.st_mode) and stat.S_ISREG(t.st_mode) and s.st_nlink==t.st_nlink==1 and s.st_dev==t.st_dev
 assert (stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid)==(stat.S_IMODE(t.st_mode),t.st_uid,t.st_gid) and s.st_uid==os.getuid()
 temporary=guarded(target.with_name(target.name+'.share076'));assert not temporary.exists()
 rows.append(dict(target=str(target),source=str(source),temporary=str(temporary),bytes=len(raw),sha256=sha(raw),old_inode=s.st_ino,source_inode=t.st_ino,mode=stat.S_IMODE(s.st_mode),uid=s.st_uid,gid=s.st_gid,mtime_ns=s.st_mtime_ns,atime_ns=s.st_atime_ns))
assert rows and sum(r['bytes'] for r in rows)<=16*1024**2
plan=dict(rows=rows,scope='Only closed redundant reserve payload copies001/003; no opaque index backup or original evidence path. Both complete paths and bytes remain. Before modification restore independent copies and recorded per-path metadata.',controller_sha256=sha(read(Path(__file__))))
private=guarded(stage/'plan.json');private.write_text(json.dumps(plan,indent=2)+'\n');controller=guarded(stage/'controller.py');controller.write_bytes(read(Path(__file__)))
sync_retained([private,controller,*[Path(r[k]) for r in rows for k in ['target','source']]],[stage,stage.parent,a,b])
for row in rows:
 target=guarded(Path(row['target']));source=guarded(Path(row['source']));temporary=guarded(Path(row['temporary']))
 assert read(target)==read(source) and target.lstat().st_ino==row['old_inode'] and source.lstat().st_ino==row['source_inode']
 os.link(source,temporary);os.replace(temporary,target);assert read(target)==read(source) and target.stat().st_ino==source.stat().st_ino
sync_retained([],[a,b]);result=dict(format='core038.closed-publication-copy-sharing076.v1',files=len(rows),cache_bytes_reclaimed=sum(r['bytes'] for r in rows),all_paths_and_full_bytes_preserved=True,opaque_index_backups_untouched=True,whole_product_complete=False)
out=guarded(E/'closed-publication-copy-sharing076.json');out.write_text(json.dumps(result,indent=2)+'\n');sync_retained([out],[E]);print(json.dumps(result))
