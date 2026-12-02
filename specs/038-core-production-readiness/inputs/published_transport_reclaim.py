"""Reclaim registered closed raw transports after complete published archive checks."""
import gzip,hashlib,io,json,os,stat,subprocess,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
sha=lambda raw:hashlib.sha256(raw).hexdigest()
manifest=guarded(E/'single-migration-model-pilot-001/manifest.json');raw=read(manifest)
base='12df6d8a8fca1400328574edc6a1d78fd95919c1';assert raw==subprocess.check_output(['git','show',base+':'+str(manifest.relative_to(R))],cwd=R)
m=json.loads(raw);archive=guarded(manifest.parent/'inputs.tar.xz');ar=read(archive);assert (len(ar),sha(ar))==(m['archive_bytes'],m['archive_sha256'])
policy=guarded(F/'inputs/single-migration-retention-policy.json');registrations=json.loads(read(policy))['proof_transport_scope'];assert len(registrations)==4
entries={row['path']:row for row in m['entries']};rows=[];inodes={}
with tarfile.open(archive,'r:xz')as tar:
 assert tar.getnames()==[row['name']for row in m['members']]
 for member in m['members']:
  assert member['bytes']<=32*1024**2
  h=hashlib.sha256();size=0
  with tar.extractfile(member['name'])as stream:
   for block in iter(lambda:stream.read(65536),b''):size+=len(block);assert size<=32*1024**2;h.update(block)
  assert (size,h.hexdigest())==(member['bytes'],member['sha256'])
 for registered in registrations:
  parts=Path(registered['path']).parts;assert not any(n in ['parameters.bin','compression_prover_key.bin']for n in parts)
  path=guarded(Path(registered['path']));assert path.is_relative_to(P/'single-migration-model-checks')
  run=registered['successful_run'];require_closed(json.loads(read(guarded(E/run/'receipt.json'))),json.loads(read(guarded(E/(run+'-source-after.json')))),{0})
  entry=entries[str(path)];st=path.lstat();assert stat.S_ISREG(st.st_mode)and st.st_uid==os.getuid()
  value=read(path);assert (len(value),sha(value))==(entry['bytes'],entry['sha256'])and entry['sha256']==registered['expected_sha256']
  assert tar.extractfile(entry['archive_member']).read(32*1024**2+1)==value
  key=(st.st_dev,st.st_ino);group=inodes.setdefault(key,{'links':st.st_nlink,'paths':0,'allocated':st.st_blocks*512});group['paths']+=1
  rows.append({'path':str(path),'bytes':len(value),'sha256':sha(value),'archive':str(archive),'archive_member':entry['archive_member'],'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'inode':st.st_ino,'device':st.st_dev,'nlink':st.st_nlink,'successful_run':run})
assert all(v['links']==v['paths']for v in inodes.values())
target=guarded(manifest.with_suffix('.json.gz'));assert not target.exists();encoded=gzip.compress(raw,compresslevel=9,mtime=0)
with gzip.GzipFile(fileobj=io.BytesIO(encoded))as stream:decoded=stream.read(32*1024**2+1)
assert decoded==raw;ms=manifest.lstat()
plan={'format':'core038.published-single-transport-reclamation.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'published_commit':base,'archive_sha256':m['archive_sha256'],'rows':rows,'manifest':{'path':str(manifest),'gzip_path':str(target),'bytes':len(raw),'sha256':sha(raw),'gzip_bytes':len(encoded),'gzip_sha256':sha(encoded),'mode':stat.S_IMODE(ms.st_mode),'uid':ms.st_uid,'gid':ms.st_gid},'restoration':'Before ANY historical raw-path consumer restore the full exact gzip manifest and standard tar proof members with recorded bytes/SHA/mode/current owner. Complete checked good/invalid proofs and original outcomes remain unchanged in published048. No current proof, compiled product, source, native application, SDK, MIR or protected parameter artifact is removed.'}
pp=guarded(E/'published-transport-reclaim-native049001-plan.json');assert not pp.exists();pp.write_text(json.dumps(plan,indent=2)+'\n')
target.write_bytes(encoded);os.chmod(target,stat.S_IMODE(ms.st_mode))
with gzip.GzipFile(fileobj=io.BytesIO(read(target)))as stream:decoded=stream.read(32*1024**2+1)
assert decoded==read(manifest);manifest.unlink()
for row in rows:
 path=guarded(Path(row['path']));st=path.lstat();assert (st.st_dev,st.st_ino,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(row['device'],row['inode'],row['uid'],row['gid'],row['mode']);assert sha(read(path))==row['sha256'];path.unlink()
result={'format':'core038.published-single-transport-reclamation-result.v1','plan_sha256':sha(read(pp)),'raw_paths_reclaimed':len(rows),'cache_allocated_bytes_reclaimed':sum(v['allocated']for v in inodes.values()),'artifact_bytes_reclaimed':len(raw)-len(encoded),'all_original_bytes_preserved':True}
guarded(E/'published-transport-reclaim-native049001-manifest.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
