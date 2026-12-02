"""Losslessly gzip verified published archive manifests; preserve exact restoration."""
import gzip,hashlib,json,os,stat,subprocess,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
sys.path[:0]=[str(R/'experiments/kernel037')]
from runner import read,guarded
sha=lambda raw:hashlib.sha256(raw).hexdigest()
rows=[]
for name in ['operation-typing-pilot-001','expression-model-pilot-001']:
 p=guarded(E/name/'manifest.json');st=p.lstat();assert stat.S_ISREG(st.st_mode)and st.st_uid==os.getuid()
 raw=read(p);relative=str(p.relative_to(R));published=subprocess.check_output(['git','show','8b398c30b1eec0bcb63f12cd9873267b2b927719:'+relative],cwd=R);assert raw==published
 m=json.loads(raw);archive=guarded(E/name/'inputs.tar.xz');ar=read(archive);assert (len(ar),sha(ar))==(m['archive_bytes'],m['archive_sha256'])
 with tarfile.open(archive,'r:xz')as tar:
  assert tar.getnames()==[row['name']for row in m['members']]
  for member in m['members']:
   assert member['bytes']<=32*1024**2
   h=hashlib.sha256();size=0
   with tar.extractfile(member['name'])as stream:
    for block in iter(lambda:stream.read(65536),b''):
     size+=len(block);assert size<=32*1024**2;h.update(block)
   assert (size,h.hexdigest())==(member['bytes'],member['sha256'])
 q=guarded(p.with_suffix(p.suffix+'.gz'));assert not q.exists();data=gzip.compress(raw,compresslevel=9,mtime=0);q.write_bytes(data);os.chmod(q,stat.S_IMODE(st.st_mode));assert gzip.decompress(read(q))==raw
 rows.append({'path':relative,'gzip_path':str(q.relative_to(R)),'bytes':len(raw),'sha256':sha(raw),'gzip_bytes':len(data),'gzip_sha256':sha(data),'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'archive_path':str(archive.relative_to(R)),'archive_sha256':m['archive_sha256'],'verified_payloads':len(m['members']),'published_source_commit':'8b398c30b1eec0bcb63f12cd9873267b2b927719'})
plan=guarded(E/'cleanup143-manifest-restoration.json');assert not plan.exists();plan.write_text(json.dumps({'format':'core038.published-manifest-lossless-gzip.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'rows':rows,'restoration':'Before ANY historical raw-manifest consumer, decode complete standard gzip to recorded original path, preserve mode/current owner, verify bytes/SHA. Original published JSON bytes remain available in exact prior Git commits and gzip. Archive payloads, original outcomes and identities are unchanged.'},indent=2)+'\n')
for row in rows:
 p=guarded(R/row['path']);q=guarded(R/row['gzip_path']);assert sha(read(p))==row['sha256']and gzip.decompress(read(q))==read(p);p.unlink()
print(json.dumps({'manifests_compressed':len(rows),'bytes_reclaimed':sum(r['bytes']-r['gzip_bytes']for r in rows),'all_original_bytes_retained':True,'all_archive_payloads_verified':True}))
