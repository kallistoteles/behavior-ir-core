"""Share complete identical owned model modules, after terminal source fences only."""
import hashlib,json,os,re,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
sha=lambda raw:hashlib.sha256(raw).hexdigest()
label=sys.argv[1];assert re.fullmatch('[a-z0-9-]+',label)
controllers={'model_gate.py':('model-checks',2),'reference_model_gate.py':('reference-model-checks',1),'relational_model_gate.py':('relational-model-checks',1),'expression_model_gate.py':('expression-model-checks',1),'operation_typing_gate.py':('operation-typing-checks',1),'transition_model_gate.py':('transition-model-checks',1),'read_model_gate.py':('read-model-checks',1),'migration_model_gate.py':('migration-model-checks',1)}
subjects=[]
for entry in sorted(guarded(E).iterdir()):
 if not re.fullmatch('[a-zA-Z0-9-]+',entry.name):continue
 entry=guarded(entry)
 if not stat.S_ISDIR(entry.lstat().st_mode):continue
 rp=guarded(entry/'receipt.json');ap=guarded(E/(entry.name+'-source-after.json'))
 if not rp.exists() or not ap.exists():continue
 rr=read(rp);aa=read(ap);r,a=json.loads(rr),json.loads(aa)
 qualified_killed=(entry.name=='migration-model-axiom-root001' and r.get('exit_code')==-9 and r.get('stop_reason')=='CacheGrowthLimit' and r.get('leftovers_killed')is True)
 if not(r.get('tree_empty')is True and r.get('group_empty')is True and (r.get('leftovers_killed')is False or qualified_killed)and a.get('source_unchanged')is True):continue
 for index,arg in enumerate(r.get('argv',[])):
  if Path(arg).name not in controllers:continue
  group,offset=controllers[Path(arg).name]
  if index+offset>=len(r['argv']):continue
  name=r['argv'][index+offset]
  if re.fullmatch('[a-zA-Z0-9-]+',name):subjects.append((group,name,entry.name,r,sha(rr),sha(aa)))
files=[]
for group,name,run,r,rr,aa in subjects:
 root=guarded(P/group/name/'compiled/Core038')
 if not root.exists():continue
 for entry in sorted(root.iterdir()):
  if not re.fullmatch('[A-Za-z0-9_]+[.]olean',entry.name):continue
  path=guarded(entry);st=path.lstat()
  if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid():continue
  raw=read(path)
  key=(path.name,len(raw),sha(raw),st.st_dev,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))
  files.append((key,path,st,run,r,rr,aa))
assert len(files)<10000
canonical={}
for key,path,st,run,r,rr,aa in files:
 if r.get('exit_code')==0 and r.get('stop_reason') is None:canonical.setdefault(key,(path,st,run,rr,aa))
rows=[];seen=set()
for key,path,st,run,r,rr,aa in files:
 if key not in canonical or st.st_nlink!=1 or (st.st_dev,st.st_ino) in seen:continue
 base,bs,brun,brr,baa=canonical[key]
 if st.st_ino==bs.st_ino:continue
 assert read(path)==read(base)
 seen.add((st.st_dev,st.st_ino))
 rows.append({'path':str(path),'canonical':str(base),'inode_before':st.st_ino,'canonical_inode':bs.st_ino,'bytes':key[1],'sha256':key[2],'device':st.st_dev,'uid':st.st_uid,'gid':st.st_gid,'mode':stat.S_IMODE(st.st_mode),'allocated_bytes':st.st_blocks*512,'run':run,'exit_code':r['exit_code'],'stop_reason':r['stop_reason'],'leftovers_killed':r['leftovers_killed'],'receipt_sha256':rr,'source_after_sha256':aa,'canonical_successful_run':brun,'canonical_receipt_sha256':brr,'canonical_source_after_sha256':baa})
plan=guarded(E/('cleanup159-'+label+'-plan.json'));result=guarded(E/('cleanup159-'+label+'-manifest.json'));assert not plan.exists() and not result.exists()
plan.write_text(json.dumps({'format':'core038.closed-model-module-sharing.v2','controller_sha256':sha(read(guarded(Path(__file__)))),'rows':rows,'scope':'Named model controllers and regular Core038 olean files only, closed unchanged-source owned w039 subjects. Only migration-model-axiom-root001 additionally permits its explicitly closed killed CacheGrowthLimit source; the original failure remains. Each duplicate must completely equal a complete module from a successful terminal run, including filename, bytes, owner, mode and device. Preserve all paths, source, proof exports, SDK and actual run outcomes. No protected files or unique failed MIR are accessed.'},indent=2)+'\n')
for row in rows:
 path=guarded(Path(row['path']));base=guarded(Path(row['canonical']));st=path.lstat();bs=base.lstat()
 assert st.st_ino==row['inode_before'] and st.st_nlink==1 and bs.st_ino==row['canonical_inode']
 assert read(path)==read(base) and sha(read(path))==row['sha256']
 assert (st.st_dev,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(row['device'],row['uid'],row['gid'],row['mode'])
 temp=guarded(path.with_name(path.name+'.share159-'+label));assert not temp.exists()
 os.link(base,temp);os.replace(temp,path)
for row in rows:
 path=guarded(Path(row['path']));st=path.lstat()
 assert st.st_ino==row['canonical_inode'] and sha(read(path))==row['sha256']
 assert (st.st_dev,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(row['device'],row['uid'],row['gid'],row['mode'])
value={'format':'core038.closed-model-module-sharing-result.v2','plan_sha256':sha(read(plan)),'copies_shared':len(rows),'allocated_bytes_reclaimed':sum(row['allocated_bytes']for row in rows),'all_paths_bytes_and_metadata_preserved':True}
result.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(value))
