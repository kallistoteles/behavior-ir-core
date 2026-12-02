"""Reclaim six closed raw proof transports only after full published archive verification."""
import hashlib,json,os,stat,subprocess,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
sha=lambda raw:hashlib.sha256(raw).hexdigest()
manifest=guarded(E/'read-model-pilot-001/manifest.json');mr=read(manifest)
assert mr==subprocess.check_output(['git','show','44f6bb3a3b62c5e1774a083283ddfdf45c070e81:'+str(manifest.relative_to(R))],cwd=R)
m=json.loads(mr);archive=guarded(E/'read-model-pilot-001/inputs.tar.xz');assert (len(read(archive)),sha(read(archive)))==(m['archive_bytes'],m['archive_sha256'])
policy=json.loads(read(guarded(F/'inputs/read-retention-policy.json')));assert policy['proof_transport_file_bytes']==32*1024**2
entries={row['path']:row for row in m['entries']};rows=[];inodes={}
allowed_rows=list(policy['proof_transport_scope'])
for suffix in ['check/export-roots/stdout.txt','check/wrong-root-proof.jsonl']:
 p=guarded(P/'read-model-checks/proof1'/suffix);entry=entries[str(p)]
 allowed_rows.append({'path':str(p),'expected_sha256':entry['sha256'],'successful_run':None})
with tarfile.open(archive,'r:xz')as tar:
 for allowed in allowed_rows:
  run=allowed['successful_run']
  if run:require_closed(json.loads(read(guarded(E/run/'receipt.json'))),json.loads(read(guarded(E/(run+'-source-after.json')))),{0})
  else:
   r=json.loads(read(guarded(E/'read-model-proof001/receipt.json')));a=json.loads(read(guarded(E/'read-model-proof001-source-after.json')))
   assert r['exit_code']==-9 and r['stop_reason']=='CacheGrowthLimit' and r['leftovers_killed']is False and r['tree_empty']is True and r['group_empty']is True and a['source_unchanged']is True
  p=guarded(Path(allowed['path']));st=p.lstat();assert stat.S_ISREG(st.st_mode)and st.st_uid==os.getuid()and st.st_size<=32*1024**2
  entry=entries[str(p)];assert (entry['bytes'],entry['sha256'])==(st.st_size,allowed['expected_sha256'])
  h=hashlib.sha256();size=0
  with p.open('rb')as stream:
   for block in iter(lambda:stream.read(65536),b''):
    size+=len(block);assert size<=32*1024**2;h.update(block)
  assert (size,h.hexdigest())==(entry['bytes'],entry['sha256'])
  h=hashlib.sha256();size=0
  with tar.extractfile(entry['archive_member'])as stream:
   for block in iter(lambda:stream.read(65536),b''):
    size+=len(block);assert size<=32*1024**2;h.update(block)
  assert (size,h.hexdigest())==(entry['bytes'],entry['sha256'])
  key=(st.st_dev,st.st_ino);group=inodes.setdefault(key,{'links':st.st_nlink,'paths':0,'allocated':st.st_blocks*512});group['paths']+=1
  rows.append({'path':str(p),'bytes':st.st_size,'sha256':entry['sha256'],'archive':str(archive),'archive_member':entry['archive_member'],'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'inode':st.st_ino,'device':st.st_dev,'nlink':st.st_nlink})
assert len(rows)==6 and all(v['paths']==v['links']for v in inodes.values())
plan=guarded(E/'cleanup151-plan.json');result=guarded(E/'cleanup151-manifest.json');assert not plan.exists()and not result.exists()
plan.write_text(json.dumps({'format':'core038.published-proof-transport-reclamation.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'manifest_sha256':sha(mr),'archive_sha256':m['archive_sha256'],'rows':rows,'restoration':'Before ANY historical raw-path consumer, restore full exact standard-tar member to recorded path/mode/current owner and verify bytes/SHA. Complete good/invalid proofs remain in the unchanged published046 archive. No partial current proof, source, checker, native app, SDK, MIR or parameter artifact is removed.'},indent=2)+'\n')
for row in rows:
 p=guarded(Path(row['path']));st=p.lstat();assert (st.st_dev,st.st_ino,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(row['device'],row['inode'],row['uid'],row['gid'],row['mode']);p.unlink()
assert sha(read(archive))==m['archive_sha256']
value={'format':'core038.published-proof-transport-reclamation-result.v1','plan_sha256':sha(read(plan)),'raw_paths_reclaimed':len(rows),'unique_inodes_reclaimed':len(inodes),'allocated_bytes_reclaimed':sum(v['allocated']for v in inodes.values()),'all_original_bytes_retained_in_published_archive':True}
result.write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(value))
