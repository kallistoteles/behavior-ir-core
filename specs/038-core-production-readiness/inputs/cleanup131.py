"""Share two fully archived identical proof exports from closed successful043 jobs."""
import hashlib,json,os,stat,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
sha=lambda raw:hashlib.sha256(raw).hexdigest()
manifest=guarded(E/'expression-model-pilot-001/manifest.json');mraw=read(manifest);m=json.loads(mraw)
archive=guarded(E/'expression-model-pilot-001/inputs.tar.xz');araw=read(archive)
assert len(araw)==m['archive_bytes'] and sha(araw)==m['archive_sha256']
entries={row['path']:row for row in m['entries']};closures=[]
for run in ['expression-model-proof003','expression-model-benign001']:
 rr=read(guarded(E/run/'receipt.json'));aa=read(guarded(E/(run+'-source-after.json')))
 require_closed(json.loads(rr),json.loads(aa),{0});closures.append({'run':run,'receipt_sha256':sha(rr),'source_after_sha256':sha(aa)})
rows=[]
with tarfile.open(archive,'r:xz') as tar:
 for suffix in ['check/export-roots/stdout.txt','check/wrong-root-proof.jsonl']:
  base=guarded(P/'expression-model-checks/proof3'/suffix);copy=guarded(P/'expression-model-checks/benign'/suffix)
  bs=base.lstat();cs=copy.lstat();b=read(base);c=read(copy)
  assert stat.S_ISREG(bs.st_mode) and stat.S_ISREG(cs.st_mode) and cs.st_nlink==1 and bs.st_ino!=cs.st_ino
  assert (bs.st_dev,bs.st_uid,bs.st_gid,stat.S_IMODE(bs.st_mode))==(cs.st_dev,cs.st_uid,cs.st_gid,stat.S_IMODE(cs.st_mode)) and cs.st_uid==os.getuid()
  assert b==c
  for path,raw in [(base,b),(copy,c)]:
   row=entries[str(path)];assert (len(raw),sha(raw))==(row['bytes'],row['sha256']) and row['mode']==stat.S_IMODE(bs.st_mode)
   with tar.extractfile(row['archive_member']) as stream:payload=stream.read(32*1024**2+1)
   assert payload==raw
  rows.append({'canonical':str(base),'path':str(copy),'canonical_inode':bs.st_ino,'inode_before':cs.st_ino,'device':cs.st_dev,'mode':stat.S_IMODE(cs.st_mode),'uid':cs.st_uid,'gid':cs.st_gid,'bytes':len(c),'sha256':sha(c),'archive_member':entries[str(copy)]['archive_member'],'allocated_bytes':cs.st_blocks*512})
plan=guarded(E/'cleanup131-plan.json');result=guarded(E/'cleanup131-manifest.json');assert not plan.exists() and not result.exists()
plan.write_text(json.dumps({'format':'core038.closed-proof-export-sharing.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'rows':rows,'closures':closures,'archive_manifest_sha256':sha(mraw),'archive_sha256':sha(araw),'scope':'Two complete exact duplicate proof exports only, verified against the complete published standard archive and closed successful043 source fences. Every raw path, byte and mode/owner remains available; good and invalid-proof exports retain their distinct meanings. No native/cache result or failed outcome is promoted.'},indent=2)+'\n')
for row in rows:
 path=guarded(Path(row['path']));base=guarded(Path(row['canonical']));assert path.lstat().st_ino==row['inode_before'] and base.lstat().st_ino==row['canonical_inode'] and read(path)==read(base) and sha(read(path))==row['sha256']
 temp=guarded(path.with_name(path.name+'.share131'));assert not temp.exists();os.link(base,temp);os.replace(temp,path)
for row in rows:
 path=guarded(Path(row['path']));st=path.lstat();assert st.st_ino==row['canonical_inode'] and sha(read(path))==row['sha256']
 assert (st.st_dev,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(row['device'],row['uid'],row['gid'],row['mode'])
value={'format':'core038.closed-proof-export-sharing-result.v1','plan_sha256':sha(read(plan)),'copies_shared':len(rows),'allocated_bytes_reclaimed':sum(row['allocated_bytes']for row in rows),'all_paths_bytes_and_metadata_preserved':True}
result.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(value))
