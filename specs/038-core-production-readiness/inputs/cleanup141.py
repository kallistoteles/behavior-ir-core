"""Share complete identical registered64MiB proof transports after closed checks."""
import hashlib,json,os,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
sha=lambda raw:hashlib.sha256(raw).hexdigest()
policy_path=guarded(F/'inputs/transition-retention-policy.json');policy=json.loads(read(policy_path));assert policy['proof_transport_file_bytes']==64*1024**2 and policy['stream_block_bytes']==65536
files=[]
for row in policy['proof_transport_scope']:
 run=row['successful_run'];require_closed(json.loads(read(guarded(E/run/'receipt.json'))),json.loads(read(guarded(E/(run+'-source-after.json')))),{0})
 result=guarded(Path(row['result_path']));assert sha(read(result))==row['result_sha256']
 p=guarded(Path(row['path']));st=p.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and st.st_size<=policy['proof_transport_file_bytes']
 h=hashlib.sha256();size=0
 with p.open('rb') as stream:
  for block in iter(lambda:stream.read(65536),b''):
   size+=len(block);assert size<=policy['proof_transport_file_bytes'];h.update(block)
 assert size==st.st_size and h.hexdigest()==row['expected_sha256']
 files.append((row,p,st,h.hexdigest()))
canonical={};rows=[]
for evidence,p,st,h in files:
 key=(st.st_dev,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode),st.st_size,h)
 if key not in canonical:canonical[key]=(p,st);continue
 base,bs=canonical[key]
 if st.st_ino==bs.st_ino:continue
 assert st.st_nlink==1
 rows.append({'path':str(p),'canonical':str(base),'inode_before':st.st_ino,'canonical_inode':bs.st_ino,'device':st.st_dev,'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'bytes':st.st_size,'sha256':h,'allocated_bytes':st.st_blocks*512,'closed_source_evidence':evidence})
assert rows
plan=guarded(E/'cleanup141-plan.json');result=guarded(E/'cleanup141-manifest.json');assert not plan.exists() and not result.exists()
plan.write_text(json.dumps({'format':'core038.closed-proof-transport-sharing.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'policy_sha256':sha(read(policy_path)),'rows':rows,'scope':'Only complete registered proof/invalid-proof transports with exact checked result hashes, same device/owner/mode and verified closed successful runs. All paths and bytes remain. The64MiB transport bound is existing checker policy; source reads and resource caps are unchanged.'},indent=2)+'\n')
for row in rows:
 p=guarded(Path(row['path']));base=guarded(Path(row['canonical']));assert p.lstat().st_ino==row['inode_before'] and base.lstat().st_ino==row['canonical_inode']
 temp=guarded(p.with_name(p.name+'.share141'));assert not temp.exists();os.link(base,temp);os.replace(temp,p)
 assert p.stat().st_ino==row['canonical_inode'] and p.stat().st_size==row['bytes']
value={'format':'core038.closed-proof-transport-sharing-result.v1','plan_sha256':sha(read(plan)),'copies_shared':len(rows),'allocated_bytes_reclaimed':sum(r['allocated_bytes']for r in rows),'all_paths_bytes_and_metadata_preserved':True}
result.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(value))
