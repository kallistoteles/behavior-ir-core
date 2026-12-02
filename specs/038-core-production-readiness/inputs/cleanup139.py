"""Share complete identical recorder snapshots from closed owned w039 evidence."""
import hashlib,json,os,re,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
sha=lambda raw:hashlib.sha256(raw).hexdigest()
label=sys.argv[1];assert re.fullmatch('[a-z0-9-]+',label)
base_run='operation-typing-proof009';base=guarded(E/base_run/'source-context/recorder.py')
br=read(guarded(E/base_run/'receipt.json'));ba=read(guarded(E/(base_run+'-source-after.json')));require_closed(json.loads(br),json.loads(ba),{0})
raw=read(base);bs=base.lstat();assert stat.S_ISREG(bs.st_mode) and bs.st_uid==os.getuid()
rows=[]
for entry in sorted(guarded(E).iterdir()):
 if not re.fullmatch('[A-Za-z0-9-]+',entry.name):continue
 entry=guarded(entry)
 if not stat.S_ISDIR(entry.lstat().st_mode):continue
 rp=guarded(entry/'receipt.json');ap=guarded(E/(entry.name+'-source-after.json'));p=guarded(entry/'source-context/recorder.py')
 if not rp.exists() or not ap.exists() or not p.exists():continue
 rr,aa=read(rp),read(ap);r,a=json.loads(rr),json.loads(aa)
 if not (type(r.get('exit_code'))is int and r['exit_code']in [0,1] and r.get('stop_reason')is None and r.get('tree_empty')is True and r.get('group_empty')is True and r.get('leftovers_killed')is False and a.get('source_unchanged')is True):continue
 st=p.lstat()
 if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_nlink!=1:continue
 if (st.st_dev,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode),st.st_size)!=(bs.st_dev,bs.st_uid,bs.st_gid,stat.S_IMODE(bs.st_mode),len(raw)):continue
 if read(p)!=raw:continue
 rows.append({'path':str(p.relative_to(R)),'canonical':str(base.relative_to(R)),'bytes':len(raw),'sha256':sha(raw),'inode_before':st.st_ino,'canonical_inode':bs.st_ino,'device':st.st_dev,'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'allocated_bytes':st.st_blocks*512,'receipt_sha256':sha(rr),'source_after_sha256':sha(aa)})
assert rows and len(rows)<10000
private=guarded(P/'cleanup-ledgers139');private.mkdir(mode=0o700,exist_ok=True)
plan=guarded(private/(label+'-plan.json'));published=guarded(E/('cleanup139-'+label+'-plan.json'));result=guarded(E/('cleanup139-'+label+'-manifest.json'));assert not any(p.exists()for p in [plan,published,result])
plan.write_text(json.dumps({'format':'core038.closed-recorder-source-sharing.v2','controller_sha256':sha(read(guarded(Path(__file__)))),'canonical_successful_run':base_run,'canonical_receipt_sha256':sha(br),'canonical_source_after_sha256':sha(ba),'rows':rows,'scope':'Only complete identical regular recorder.py snapshots under these closed owned w039 evidence runs. All paths/bytes/owners/modes and original outcomes remain. No proof, native app, SDK, MIR or protected parameter artifact is accessed. Private write-ahead plan precedes every replacement; publish it after evidence space is reclaimed.'},indent=2)+'\n')
for row in rows:
 p=guarded(R/row['path']);st=p.lstat()
 assert (st.st_ino,st.st_dev,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode),st.st_nlink)==(row['inode_before'],row['device'],row['uid'],row['gid'],row['mode'],1)
 assert read(p)==raw and base.lstat().st_ino==bs.st_ino
 temp=guarded(p.with_name('recorder.py.share139-'+label));assert not temp.exists();os.link(base,temp);os.replace(temp,p)
 assert p.stat().st_ino==bs.st_ino and read(p)==raw
published.write_bytes(read(plan))
value={'format':'core038.closed-recorder-source-sharing-result.v2','plan_sha256':sha(read(plan)),'copies_shared':len(rows),'allocated_bytes_reclaimed':sum(r['allocated_bytes']for r in rows),'all_paths_bytes_and_metadata_preserved':True}
result.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(value))
