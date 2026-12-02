"""Share identical complete owned recorder snapshots from named closed runs."""
import hashlib,json,os,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
sha=lambda raw:hashlib.sha256(raw).hexdigest()
base_run='operation-typing-proof009'
def qualify(name,codes):
 rp=guarded(E/name/'receipt.json');ap=guarded(E/(name+'-source-after.json'))
 require_closed(json.loads(read(rp)),json.loads(read(ap)),codes)
 p=guarded(E/name/'source-context/recorder.py');st=p.lstat()
 assert stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid()
 return p,st,read(p),sha(read(rp)),sha(read(ap))
base,bs,raw,br,ba=qualify(base_run,{0})
rows=[]
for name in ['transition-model-green'+str(i).zfill(3)for i in range(1,13)if i!=3]+['transition-model-laws001','transition-model-cases001','transition-model-cases002','allocation-phase24-red001','allocation-phase24-green001']:
 p,st,value,r,a=qualify(name,{0,1})
 assert value==raw and (st.st_dev,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(bs.st_dev,bs.st_uid,bs.st_gid,stat.S_IMODE(bs.st_mode))
 if st.st_ino==bs.st_ino or st.st_nlink!=1:continue
 rows.append({'path':str(p.relative_to(R)),'canonical':str(base.relative_to(R)),'bytes':len(raw),'sha256':sha(raw),'inode_before':st.st_ino,'canonical_inode':bs.st_ino,'device':st.st_dev,'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'allocated_bytes':st.st_blocks*512,'receipt_sha256':r,'source_after_sha256':a,'canonical_receipt_sha256':br,'canonical_source_after_sha256':ba})
assert rows
plan=guarded(E/'cleanup137-plan.json');assert not plan.exists()
plan.write_text(json.dumps({'format':'core038.closed-recorder-source-sharing.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'rows':rows,'scope':'Complete identical recorder.py snapshots from these explicitly named closed unchanged-source runs only. All paths, bytes, mode and owner remain intact; actual successful/failed statuses are unchanged. No historical parameters, SDK, MIR, native application or proof export is accessed.'},indent=2)+'\n')
for row in rows:
 p=guarded(R/row['path']);st=p.lstat();assert st.st_ino==row['inode_before'] and st.st_nlink==1 and read(p)==raw
 temp=guarded(p.with_name('recorder.py.share137'));assert not temp.exists()
 os.link(base,temp);os.replace(temp,p)
 assert p.stat().st_ino==bs.st_ino and read(p)==raw and stat.S_IMODE(p.stat().st_mode)==row['mode']
result={'format':'core038.closed-recorder-source-sharing-result.v1','plan_sha256':sha(read(plan)),'copies_shared':len(rows),'allocated_bytes_reclaimed':sum(r['allocated_bytes']for r in rows),'all_paths_bytes_and_metadata_preserved':True}
out=guarded(E/'cleanup137-manifest.json');assert not out.exists();out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
