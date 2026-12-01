"""Share only byte-identical complete module files from closed owned expression builds."""
import hashlib,json,os,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
sha=lambda raw:hashlib.sha256(raw).hexdigest()
cases=[('missing','red001',1),('baseline','green001',1),('baseline2','green002',1),('baseline4','green004',1),('baseline5','green005',1),('baseline6','green006',1),('baseline7','green007',1),('baseline8','green008',0)]
modules=json.loads(read(guarded(F/'inputs/expression-model-001.json')))['model_modules']
groups={}
for case,suffix,code in cases:
 run='expression-model-'+suffix;rr=read(guarded(E/run/'receipt.json'));aa=read(guarded(E/(run+'-source-after.json')))
 require_closed(json.loads(rr),json.loads(aa),{code})
 for module in modules:
  path=guarded(P/'expression-model-checks'/case/'compiled'/(module.replace('.','/')+'.olean'))
  if not path.exists():continue
  st=path.lstat();assert stat.S_ISREG(st.st_mode) and st.st_nlink==1
  raw=read(path);row={'path':str(path),'bytes':len(raw),'sha256':sha(raw),'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'device':st.st_dev,'inode_before':st.st_ino,'allocated_bytes':st.st_blocks*512,'receipt_sha256':sha(rr),'source_after_sha256':sha(aa)}
  key=(len(raw),sha(raw),row['mode'],st.st_uid,st.st_gid,st.st_dev);groups.setdefault(key,[]).append(row)
selected=[rows for rows in groups.values() if len(rows)>1]
plan=guarded(E/'cleanup121-plan.json');result=guarded(E/'cleanup121-manifest.json');assert not plan.exists() and not result.exists()
plan.write_text(json.dumps({'format':'core038.identical-closed-module-sharing.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'groups':selected,'scope':'Only complete regular .olean files in named closed owned expression projects, equal bytes/mode/owner/device. Ledger precedes replacement; all logical paths preserved. No source, proof export, tool SDK or partial failed binary is removed.'},indent=2)+'\n')
reclaimed=0;copies=0
for rows in selected:
 base=rows[0];canonical=guarded(Path(base['path']))
 for row in rows[1:]:
  path=guarded(Path(row['path']));st=path.lstat()
  assert st.st_ino==row['inode_before'] and st.st_nlink==1
  assert read(path)==read(canonical) and sha(read(path))==row['sha256']
  temp=guarded(path.with_name(path.name+'.share121'));assert not temp.exists()
  os.link(canonical,temp);os.replace(temp,path);reclaimed+=row['allocated_bytes'];copies+=1
 for row in rows:
  path=guarded(Path(row['path']));st=path.lstat()
  assert st.st_ino==base['inode_before'] and st.st_nlink==len(rows)
  assert (st.st_uid,st.st_gid,st.st_dev,stat.S_IMODE(st.st_mode))==(row['uid'],row['gid'],row['device'],row['mode'])
  assert sha(read(path))==row['sha256']
out={'format':'core038.identical-closed-module-sharing-result.v1','plan_sha256':sha(read(plan)),'groups':len(selected),'copies_shared':copies,'allocated_bytes_reclaimed':reclaimed,'all_paths_bytes_and_metadata_preserved':True}
result.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
