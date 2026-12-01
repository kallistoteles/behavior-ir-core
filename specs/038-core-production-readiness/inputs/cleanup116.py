"""Share only identical regular monitor copies from closed owned evidence runs."""
import hashlib,json,os,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
sha=lambda b:hashlib.sha256(b).hexdigest()
canonical=guarded(E/'boundary-green/source-context/recorder.py');raw=read(canonical);base=canonical.stat()
assert len(raw)==50350 and sha(raw)=='356ff1cdd38f15bf88c1dbc53ab30f5433ba562a8c635f6bf5a18483141aaeab'
rows=[]
for child in sorted(guarded(E).iterdir()):
 if child.name in ['parameters.bin','compression_prover_key.bin']:continue
 child=guarded(child)
 if not child.is_dir():continue
 receipt=guarded(child/'receipt.json');after=guarded(E/(child.name+'-source-after.json'))
 copy=guarded(child/'source-context/recorder.py')
 if not receipt.is_file() or not after.is_file() or not copy.is_file():continue
 rraw=read(receipt);araw=read(after);r=json.loads(rraw);a=json.loads(araw)
 if not (r.get('tree_empty') and r.get('group_empty') and not r.get('leftovers_killed') and a.get('source_unchanged')):continue
 st=copy.stat()
 if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:continue
 if (st.st_uid,st.st_gid,st.st_dev,stat.S_IMODE(st.st_mode))!=(base.st_uid,base.st_gid,base.st_dev,stat.S_IMODE(base.st_mode)):continue
 if read(copy)!=raw:continue
 rows.append({'path':str(copy.relative_to(F)),'bytes':len(raw),'sha256':sha(raw),
  'inode_before':st.st_ino,'device':st.st_dev,'mode':stat.S_IMODE(st.st_mode),
  'receipt_sha256':sha(rraw),'source_after_sha256':sha(araw)})
for row in rows:
 copy=guarded(F/row['path']);st=copy.stat()
 assert read(copy)==raw and st.st_ino==row['inode_before'] and st.st_nlink==1
 assert (st.st_uid,st.st_gid,st.st_dev,stat.S_IMODE(st.st_mode))==(base.st_uid,base.st_gid,base.st_dev,row['mode'])
 tmp=guarded(copy.with_name('recorder.py.share116'));assert not tmp.exists()
 os.link(canonical,tmp);os.replace(tmp,copy);assert read(copy)==raw
result={'format':'core038.identical-monitor-sharing.v1','canonical':str(canonical.relative_to(F)),
 'controller_sha256':sha(read(guarded(Path(__file__)))),'rows':rows,'bytes_reclaimed':len(rows)*len(raw),
 'scope':'Only regular identical bytes/modes/owner/device, single-link copies from closed source-unchanged trees. Every logical path and byte is preserved. No result or source status changes and no protected artifact is accessed.'}
guarded(E/'cleanup116-manifest.json').write_text(json.dumps(result,indent=2)+'\n')
ledger=guarded(E/'ARCHIVE.md');ledger.write_text(read(ledger).decode()+'\nSharing116 preserves identical monitor bytes, paths, modes and ownership for qualified closed runs as hardlinks. Exact qualifications are in cleanup116-manifest.json; no decoding or semantic status change is involved.\n')
print(json.dumps({'identical_copies_shared':len(rows),'bytes_reclaimed':result['bytes_reclaimed']}))
