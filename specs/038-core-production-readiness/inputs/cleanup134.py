"""Share complete byte-identical proof exports; retain both paths and every run outcome."""
import hashlib,json,os,re,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
sha=lambda raw:hashlib.sha256(raw).hexdigest()
first,first_run,second,second_run=sys.argv[1:5]
assert (first,first_run,second,second_run) in [('proof5','operation-typing-proof005','proof6','operation-typing-proof006'),('proof7','operation-typing-proof007','proof8','operation-typing-proof008')]
closures=[];works=[]
for case,run in [(first,first_run),(second,second_run)]:
 work=guarded(P/'operation-typing-checks'/case);works.append(work)
 rr=read(guarded(E/run/'receipt.json'));aa=read(guarded(E/(run+'-source-after.json')));r,a=json.loads(rr),json.loads(aa)
 if case==second:require_closed(r,a,{0})
 else:assert r['exit_code']==-9 and r['stop_reason']=='CacheGrowthLimit' and r['tree_empty'] and r['group_empty'] and r['leftovers_killed'] is False and a['source_unchanged']
 closures.append({'run':run,'exit_code':r['exit_code'],'stop_reason':r['stop_reason'],'receipt_sha256':sha(rr),'source_after_sha256':sha(aa)})
assert read(guarded(works[0]/'roots.json'))==read(guarded(works[1]/'roots.json'))
checked=json.loads(read(guarded(works[1]/'check/result.json')));assert checked['status']=='proved_for_declared_subject' and checked['literal_replay_control']['rejection_exit_code']==1
rows=[]
for suffix in ['check/export-roots/stdout.txt','check/wrong-root-proof.jsonl']:
 path=guarded(works[0]/suffix);base=guarded(works[1]/suffix)
 if not path.exists():continue
 raw=read(path);braw=read(base);st=path.lstat();bs=base.lstat()
 if raw!=braw:continue
 assert stat.S_ISREG(st.st_mode) and stat.S_ISREG(bs.st_mode) and st.st_nlink==1 and st.st_uid==os.getuid()
 assert (st.st_dev,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(bs.st_dev,bs.st_uid,bs.st_gid,stat.S_IMODE(bs.st_mode))
 rows.append({'path':str(path),'canonical':str(base),'inode_before':st.st_ino,'canonical_inode':bs.st_ino,'device':st.st_dev,'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'bytes':len(raw),'sha256':sha(raw),'allocated_bytes':st.st_blocks*512})
plan=guarded(E/('cleanup134-'+first+'-plan.json'));result=guarded(E/('cleanup134-'+first+'-manifest.json'));assert not plan.exists() and not result.exists()
plan.write_text(json.dumps({'format':'core038.closed-current-proof-export-sharing.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'rows':rows,'closures':closures,'canonical_result_sha256':sha(read(guarded(works[1]/'check/result.json'))),'scope':'Complete exact duplicate exports from explicitly named closed owned subjects, matched to a successful fresh kernel/invalid-proof check with identical roots. Preserve every path, byte and mode/owner. The first quota failure remains a quota failure; nonidentical or partial files are untouched.'},indent=2)+'\n')
for row in rows:
 path=guarded(Path(row['path']));base=guarded(Path(row['canonical']));assert path.lstat().st_ino==row['inode_before'] and base.lstat().st_ino==row['canonical_inode'] and read(path)==read(base) and sha(read(path))==row['sha256']
 temp=guarded(path.with_name(path.name+'.share134'));assert not temp.exists();os.link(base,temp);os.replace(temp,path)
for row in rows:
 path=guarded(Path(row['path']));st=path.lstat();assert st.st_ino==row['canonical_inode'] and sha(read(path))==row['sha256']
 assert (st.st_dev,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(row['device'],row['uid'],row['gid'],row['mode'])
value={'format':'core038.closed-current-proof-export-sharing-result.v1','plan_sha256':sha(read(plan)),'copies_shared':len(rows),'allocated_bytes_reclaimed':sum(row['allocated_bytes']for row in rows),'all_paths_bytes_and_metadata_preserved':True}
result.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(value))
