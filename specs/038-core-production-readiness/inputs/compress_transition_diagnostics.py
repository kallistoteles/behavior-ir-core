"""Losslessly retain closed transition diagnostics under the existing evidence cap."""
import gzip,hashlib,json,os,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
sha=lambda raw:hashlib.sha256(raw).hexdigest()
rows=[]
for index in range(1,13):
 name='transition-model-green'+str(index).zfill(3)
 rp=guarded(E/name/'receipt.json');ap=guarded(E/(name+'-source-after.json'))
 r,a=json.loads(read(rp)),json.loads(read(ap))
 if index==3:
  assert (r['exit_code']==1 and r['stop_reason']=='ArtifactGrowthLimit' and r['tree_empty'] is True and r['group_empty'] is True and r['leftovers_killed'] is False and a['source_unchanged'] is True)
 else:require_closed(r,a,{0,1})
 p=guarded(E/name/'stdout.txt')
 if not p.exists():continue
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid()
 raw=read(p)
 if len(raw)<32768:continue
 target=guarded(p.with_suffix(p.suffix+'.gz'));assert not target.exists()
 compressed=gzip.compress(raw,compresslevel=9,mtime=0)
 target.write_bytes(compressed);os.chmod(target,stat.S_IMODE(st.st_mode))
 assert gzip.decompress(read(target))==raw
 rows.append({'path':str(p.relative_to(R)),'gzip_path':str(target.relative_to(R)),'bytes':len(raw),'sha256':sha(raw),'gzip_bytes':len(compressed),'gzip_sha256':sha(compressed),'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'inode':st.st_ino,'device':st.st_dev,'receipt_sha256':sha(read(rp)),'source_after_sha256':sha(read(ap))})
assert rows
plan=guarded(E/'transition-model-diagnostics-compression-001.json');assert not plan.exists()
plan.write_text(json.dumps({'format':'core038.closed-transition-diagnostics-gzip.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'rows':rows,'restore':'Before any historical raw-path consumer, decode the complete standard gzip to the original path, preserve recorded mode/current owner, and verify exact bytes/SHA. The original failed outcomes remain failed. Full private per-module diagnostics remain untouched.'},indent=2)+'\n')
for row in rows:
 p=guarded(R/row['path']);target=guarded(R/row['gzip_path']);st=p.lstat()
 assert (st.st_ino,st.st_dev,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(row['inode'],row['device'],row['uid'],row['gid'],row['mode'])
 assert sha(read(p))==row['sha256'] and gzip.decompress(read(target))==read(p)
 p.unlink()
print(json.dumps({'diagnostics_compressed':len(rows),'apparent_bytes_reclaimed':sum(r['bytes']-r['gzip_bytes']for r in rows),'all_original_bytes_retained':True}))
