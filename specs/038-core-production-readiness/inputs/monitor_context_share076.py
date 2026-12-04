"""Share immutable byte-identical closed monitor-source copies, preserving every path."""
import hashlib,json,os,re,resource,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from retention_io068 import sync_retained
resource.setrlimit(resource.RLIMIT_CPU,(240,240));resource.setrlimit(resource.RLIMIT_AS,(512*1024**2,512*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase50'))
sha=lambda raw:hashlib.sha256(raw).hexdigest()
stage=guarded(P/'closed-monitor-context-sharing076001');stage.mkdir(mode=0o700)
captured=guarded(stage/'controller.py');captured.write_bytes(read(Path(__file__)));sync_retained([captured],[stage,stage.parent])
receipt=read(E/'canonical-055/receipt.json');after=read(E/'canonical-055-source-after.json');r,a=json.loads(receipt),json.loads(after)
assert r['exit_code']==-9 and r['stop_reason']=='WallLimit' and r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and a['source_unchanged']
blocked={'parameters.bin','compression_prover_key.bin','core.mir'}
read_total=0;selected=[]
def bounded(path,limit):
 global read_total
 p=guarded(path);s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid()
 if s.st_size>limit or read_total+s.st_size>512*1024**2:return None
 raw=read(p);read_total+=len(raw);return raw
for entry in sorted(os.scandir(guarded(E)),key=lambda entry:entry.name):
 if len(selected)>=1024:break
 if entry.name in blocked or not re.fullmatch('[A-Za-z0-9-]+',entry.name):continue
 s=entry.stat(follow_symlinks=False)
 if not stat.S_ISDIR(s.st_mode):continue
 root=guarded(Path(entry.path));rp=guarded(root/'receipt.json');ap=guarded(E/(entry.name+'-source-after.json'));p=guarded(root/'source-context/recorder.py')
 if not rp.exists() or not ap.exists() or not p.exists():continue
 rr=bounded(rp,512*1024);aa=bounded(ap,16*1024)
 if rr is None or aa is None:continue
 rec,source_after=json.loads(rr),json.loads(aa)
 if rec.get('tree_empty') is not True or rec.get('group_empty') is not True or source_after.get('source_unchanged') is not True:continue
 ref=rec.get('monitor_source_ref',{})
 if ref.get('root_id')!='work' or ref.get('path')!=entry.name+'/source-context/recorder.py':continue
 st=p.lstat()
 if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_nlink!=1 or not 1<=st.st_size<=256*1024:continue
 raw=bounded(p,256*1024)
 if raw is None:break
 assert (len(raw),sha(raw))==(ref['bytes'],ref['sha256'])
 selected.append(dict(path=str(p.relative_to(F)),bytes=len(raw),sha256=sha(raw),mode=stat.S_IMODE(st.st_mode),uid=st.st_uid,gid=st.st_gid,inode=st.st_ino,device=st.st_dev,mtime_ns=st.st_mtime_ns,atime_ns=st.st_atime_ns,receipt_sha256=sha(rr),source_after_sha256=sha(aa)))
groups={}
for row in selected:groups.setdefault(tuple(row[k] for k in ['bytes','sha256','mode','uid','gid']),[]).append(row)
groups=[rows for rows in groups.values() if len(rows)>1]
assert groups
for rows in groups:
 first=read(guarded(F/rows[0]['path']))
 for row in rows[1:]:assert read(guarded(F/row['path']))==first
plan=dict(format='core038.closed-monitor-context-sharing076.v1',groups=groups,controller_sha256=sha(read(Path(__file__))),closure_receipt_sha256=sha(receipt),closure_source_after_sha256=sha(after),limits=dict(cpu_seconds=240,address_space_bytes=512*1024**2,receipt_read_bytes=512*1024,file_bytes=256*1024,aggregate_qualification_read_bytes=512*1024**2,selected_names=1024,public_plan_bytes=1024*1024),qualification_read_bytes=read_total,restoration='All exact source paths/bytes/modes/owners remain. Treat shared monitor-source copies as immutable. Before independent mutation or timestamp-sensitive consumers, copy the complete anchor bytes into each original independent regular file and restore each recorded mode,uid,gid,mtime_ns,atime_ns. Historical success/failure/acceptance stays unchanged.',validation_acceptance=False,whole_product_complete=False)
raw=(json.dumps(plan,indent=2)+'\n').encode();assert len(raw)<=1024*1024
private_plan=guarded(stage/'plan.json');private_plan.write_bytes(raw)
public_plan=guarded(E/'monitor-context-sharing-076-plan.json')
with public_plan.open('xb') as out:out.write(raw)
anchors=[guarded(F/rows[0]['path']) for rows in groups]
dirs=[stage,stage.parent,E,F/'inputs']
for anchor in anchors:dirs.extend([anchor.parent,anchor.parent.parent])
sync_retained([captured,Path(__file__),private_plan,public_plan,*anchors],dirs)
changed=0
for rows in groups:
 anchor=guarded(F/rows[0]['path']);original=read(anchor)
 for row in rows[1:]:
  path=guarded(F/row['path']);s=path.lstat()
  assert (s.st_dev,s.st_ino,s.st_nlink,s.st_size,stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid,s.st_mtime_ns)==(row['device'],row['inode'],1,row['bytes'],row['mode'],row['uid'],row['gid'],row['mtime_ns'])
  assert read(path)==original
  temporary=guarded(path.parent/'.monitor-share076.tmp');assert not temporary.exists()
  os.link(anchor,temporary);sync_retained([],[path.parent]);os.replace(temporary,path);sync_retained([],[path.parent]);changed+=1
 for row in rows:
  path=guarded(F/row['path']);s=path.lstat();anchor_stat=anchor.lstat()
  assert (s.st_dev,s.st_ino,s.st_nlink)==(anchor_stat.st_dev,anchor_stat.st_ino,len(rows))
  assert (s.st_size,stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid)==(row['bytes'],row['mode'],row['uid'],row['gid'])
  assert read(path)==original
result=dict(format=plan['format'],groups=len(groups),source_paths_preserved=sum(len(rows) for rows in groups),replaced_independent_inode_names=changed,unique_payload_bytes_reclaimed=sum(rows[0]['bytes']*(len(rows)-1) for rows in groups),all_raw_paths_bytes_modes_owners_preserved=True,validation_acceptance=False,whole_product_complete=False)
output=guarded(E/'monitor-context-sharing-076-result.json')
with output.open('x') as out:out.write(json.dumps(result,indent=2)+'\n')
sync_retained([output],[E]);print(json.dumps(result))
