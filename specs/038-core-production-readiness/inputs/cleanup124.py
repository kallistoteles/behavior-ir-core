"""Share baseline-identical modules from closed model jobs within this owned allocation."""
import hashlib,json,os,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
sha=lambda raw:hashlib.sha256(raw).hexdigest()
controllers={'model_gate.py':('model-checks',2),'reference_model_gate.py':('reference-model-checks',1),'relational_model_gate.py':('relational-model-checks',1),'expression_model_gate.py':('expression-model-checks',1)}
modules=['Numeric','Sequencing','ValueDomain','References','Relational','Expressions']
canonical={}
for module in modules:
 path=guarded(P/'expression-model-checks/baseline8/compiled/Core038'/(module+'.olean'));raw=read(path);st=path.lstat()
 canonical[module]=(path,raw,st)
rows=[];seen=set()
for child in sorted(guarded(E).iterdir()):
 if not child.name.replace('-','').isalnum():continue
 child=guarded(child)
 if not stat.S_ISDIR(child.lstat().st_mode):continue
 receipt=guarded(child/'receipt.json');after=guarded(E/(child.name+'-source-after.json'))
 if not receipt.exists() or not after.exists():continue
 rr=read(receipt);aa=read(after);r,a=json.loads(rr),json.loads(aa)
 if not (r.get('tree_empty') and r.get('group_empty') and not r.get('leftovers_killed') and a.get('source_unchanged')):continue
 argv=r.get('argv',[]);subject=None
 for index,arg in enumerate(argv):
  filename=Path(arg).name
  if filename in controllers and index+controllers[filename][1]<len(argv):
   group,offset=controllers[filename];name=argv[index+offset]
   if name.replace('-','').isalnum():subject=(group,name)
 if subject is None:continue
 group,name=subject
 for module,(base,raw,bs) in canonical.items():
  path=guarded(P/group/name/'compiled/Core038'/(module+'.olean'))
  if not path.exists():continue
  st=path.lstat()
  if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or (st.st_dev,st.st_ino) in seen:continue
  if (st.st_dev,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))!=(bs.st_dev,bs.st_uid,bs.st_gid,stat.S_IMODE(bs.st_mode)):continue
  if read(path)!=raw:continue
  seen.add((st.st_dev,st.st_ino))
  rows.append({'path':str(path),'canonical':str(base),'inode_before':st.st_ino,'canonical_inode':bs.st_ino,'bytes':len(raw),'sha256':sha(raw),'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'device':st.st_dev,'allocated_bytes':st.st_blocks*512,'run':child.name,'exit_code':r['exit_code'],'stop_reason':r['stop_reason'],'receipt_sha256':sha(rr),'source_after_sha256':sha(aa)})
plan=guarded(E/'cleanup124-plan.json');result=guarded(E/'cleanup124-manifest.json');assert not plan.exists() and not result.exists()
plan.write_text(json.dumps({'format':'core038.closed-model-module-sharing.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'rows':rows,'scope':'Named model controllers only, closed unchanged-source jobs in owned w039. Only single-link complete regular modules identical to the preserved successful baseline bytes/mode/owner/device. Every path remains; failure statuses, raw exports, partial products, SDK and protected artifacts remain unchanged.'},indent=2)+'\n')
reclaimed=0
for row in rows:
 path=guarded(Path(row['path']));base=guarded(Path(row['canonical']));st=path.lstat()
 assert st.st_ino==row['inode_before'] and st.st_nlink==1 and read(path)==read(base) and sha(read(path))==row['sha256']
 temp=guarded(path.with_name(path.name+'.share124'));assert not temp.exists()
 os.link(base,temp);os.replace(temp,path);reclaimed+=row['allocated_bytes']
for row in rows:
 path=guarded(Path(row['path']));st=path.lstat()
 assert st.st_ino==row['canonical_inode'] and sha(read(path))==row['sha256']
 assert (st.st_dev,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(row['device'],row['uid'],row['gid'],row['mode'])
out={'format':'core038.closed-model-module-sharing-result.v1','plan_sha256':sha(read(plan)),'copies_shared':len(rows),'allocated_bytes_reclaimed':reclaimed,'all_paths_bytes_and_metadata_preserved':True}
result.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
