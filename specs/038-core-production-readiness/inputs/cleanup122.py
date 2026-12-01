"""Share identical later closed expression modules with the preserved baseline copies."""
import hashlib,json,os,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
sha=lambda raw:hashlib.sha256(raw).hexdigest()
base_run='expression-model-green008'
require_closed(json.loads(read(guarded(E/base_run/'receipt.json'))),json.loads(read(guarded(E/(base_run+'-source-after.json')))),{0})
modules=json.loads(read(guarded(F/'inputs/expression-model-001.json')))['model_modules']
groups={}
for case,suffix,code in [('laws','laws001',1),('laws2','laws002',1),('laws3','laws003',1),('laws4','laws004',0)]:
 run='expression-model-'+suffix;rr=read(guarded(E/run/'receipt.json'));aa=read(guarded(E/(run+'-source-after.json')));require_closed(json.loads(rr),json.loads(aa),{code})
 for module in modules:
  relative=module.replace('.','/')+'.olean'
  base=guarded(P/'expression-model-checks/baseline8/compiled'/relative)
  path=guarded(P/'expression-model-checks'/case/'compiled'/relative)
  if not base.exists() or not path.exists():continue
  old=read(base);raw=read(path);st=path.lstat();bs=base.lstat()
  if raw!=old:continue
  assert stat.S_ISREG(st.st_mode) and stat.S_ISREG(bs.st_mode) and st.st_nlink==1
  assert (st.st_uid,st.st_gid,st.st_dev,stat.S_IMODE(st.st_mode))==(bs.st_uid,bs.st_gid,bs.st_dev,stat.S_IMODE(bs.st_mode))
  row={'path':str(path),'inode_before':st.st_ino,'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'device':st.st_dev,'bytes':len(raw),'sha256':sha(raw),'allocated_bytes':st.st_blocks*512,'receipt_sha256':sha(rr),'source_after_sha256':sha(aa)}
  if str(base) not in groups:groups[str(base)]={'canonical_inode':bs.st_ino,'canonical_nlink':bs.st_nlink,'rows':[]}
  groups[str(base)]['rows'].append(row)
plan=guarded(E/'cleanup122-plan.json');result=guarded(E/'cleanup122-manifest.json');assert not plan.exists() and not result.exists()
plan.write_text(json.dumps({'format':'core038.later-closed-module-sharing.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'groups':groups,'scope':'Only identical complete regular module files from named closed source-unchanged projects; qualification before replacement, all paths/bytes/metadata retained. No partial product or SDK mutation.'},indent=2)+'\n')
reclaimed=0;copies=0
for name,group in groups.items():
 canonical=guarded(Path(name))
 for row in group['rows']:
  path=guarded(Path(row['path']));assert path.lstat().st_ino==row['inode_before'] and path.lstat().st_nlink==1
  assert read(path)==read(canonical) and sha(read(path))==row['sha256']
  temp=guarded(path.with_name(path.name+'.share122'));assert not temp.exists()
  os.link(canonical,temp);os.replace(temp,path);reclaimed+=row['allocated_bytes'];copies+=1
 for row in group['rows']:
  path=guarded(Path(row['path']));st=path.lstat()
  assert st.st_ino==group['canonical_inode'] and st.st_nlink==group['canonical_nlink']+len(group['rows'])
  assert (st.st_uid,st.st_gid,st.st_dev,stat.S_IMODE(st.st_mode))==(row['uid'],row['gid'],row['device'],row['mode'])
  assert sha(read(path))==row['sha256']
out={'format':'core038.later-closed-module-sharing-result.v1','plan_sha256':sha(read(plan)),'copies_shared':copies,'allocated_bytes_reclaimed':reclaimed,'all_paths_bytes_and_metadata_preserved':True}
result.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
