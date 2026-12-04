"""Reuse complete qualified closed077 copies for a temporary index-write reserve."""
import hashlib,json,os,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from run import select_allocation
from retention_io068 import sync_retained
from publication_restore077 import restore_reserve
from source_manifest import verify
from guarded_inventory076 import walk_regular_files
from phase_profile_logic import require_closed
sha=lambda raw:hashlib.sha256(raw).hexdigest()
stage=guarded(P/'timing-index-reserve078001');mode=sys.argv[1]
assert not guarded(P/'active-tree.json').exists();allocation_check(select_allocation(F,'phase53'))
quality=json.loads(read(E/'current-native-quality-021.json'));verify(R,E,quality['files_manifest'])
if mode=='prepare':
 assert not stage.exists() or not any(stage.iterdir())
 stage.mkdir(mode=0o700,exist_ok=True);old=json.loads(read(P/'diagnosis-index-reserve077001/plan.json'));rows=[]
 for prior in old['rows']:
  path=guarded(Path(prior['path']))
  if path==E/quality['files_manifest']['path'] or not path.exists():continue
  raw=read(path);copy=guarded(Path(prior['copy']))
  if (len(raw),sha(raw))!=(prior['bytes'],prior['sha256']):continue
  assert raw==read(copy);s=path.lstat();assert stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid() and s.st_nlink==1
  rows.append({**prior,'inode':s.st_ino,'device':s.st_dev,'mode':stat.S_IMODE(s.st_mode),'uid':s.st_uid,'gid':s.st_gid,'mtime_ns':s.st_mtime_ns,'atime_ns':s.st_atime_ns})
 newpaths=[E/'complete-timing-078/inputs.tar.xz',E/'commit-diagnosis-077/inputs.tar.xz']
 for name,code in {'latency078-profile-prepare001':1,'latency078-profile-prepare002':0,'latency078-profile-build001':1,'latency078-embedded-prepare001':0,'latency078-profile-build002':0,'latency078-profile-run001':0,'latency078-profile-finish001':0}.items():
  require_closed(json.loads(read(E/name/'receipt.json')),json.loads(read(E/(name+'-source-after.json'))),{code})
  newpaths.extend(walk_regular_files(E/name))
 extra=[];extra_bytes=0;selected={row['path'] for row in rows}
 for path in newpaths:
  path=guarded(path)
  if str(path) in selected:continue
  info=path.lstat()
  if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or info.st_nlink!=1:continue
  raw=read(path)
  assert extra_bytes+len(raw)<=2*1024**2
  copy=guarded(stage/('new-'+str(len(extra))+'.bin'))
  with copy.open('xb') as stream:stream.write(raw)
  assert read(copy)==raw;extra_bytes+=len(raw)
  extra.append(dict(path=str(path),copy=str(copy),bytes=len(raw),sha256=sha(raw),inode=info.st_ino,device=info.st_dev,mode=stat.S_IMODE(info.st_mode),uid=info.st_uid,gid=info.st_gid,mtime_ns=info.st_mtime_ns,atime_ns=info.st_atime_ns,restore_stage=str(path.with_name(path.name+'.publication076-restore')),deferred_until_blobs=True))
 rows.extend(extra)
 assert sum(row['bytes'] for row in rows)>=14*1000**2
 plan=dict(base='7bf7100d0373376ed91cb6c25377b5ff827eb6de',rows=rows,bytes=sum(row['bytes'] for row in rows),scope='Only the explicitly qualified closed077 reserve files whose complete retained copies and current bytes still agree. All temporarily retired originals must be restored before completion; current quality021 source manifest excluded.',whole_product_complete=False)
 (stage/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');(stage/'controller.py').write_bytes(read(Path(__file__)))
 sync_retained([stage/'plan.json',stage/'controller.py',*[Path(row['copy']) for row in rows]],[stage,stage.parent]);print(json.dumps(dict(prepared=len(rows),bytes=plan['bytes'])))
elif mode in ['release','release-new']:
 plan=json.loads(read(stage/'plan.json'))
 for row in plan['rows']:
  if bool(row.get('deferred_until_blobs'))!=(mode=='release-new'):continue
  path=guarded(Path(row['path']));s=path.lstat()
  assert (s.st_dev,s.st_ino,s.st_nlink,stat.S_IMODE(s.st_mode),s.st_uid,s.st_gid,s.st_mtime_ns,s.st_size)==(row['device'],row['inode'],1,row['mode'],row['uid'],row['gid'],row['mtime_ns'],row['bytes'])
  assert read(path)==read(Path(row['copy'])) and sha(read(path))==row['sha256'];path.unlink()
 sync_retained([],[Path(row['path']).parent for row in plan['rows']]);print(json.dumps(dict(released=sum(bool(row.get('deferred_until_blobs'))==(mode=='release-new') for row in plan['rows']))))
elif mode=='restore':
 plan=json.loads(read(stage/'plan.json'));print(json.dumps(dict(restored=restore_reserve(plan['rows'],stage))))
else:raise ValueError('ReserveMode')
verify(R,E,quality['files_manifest'])
