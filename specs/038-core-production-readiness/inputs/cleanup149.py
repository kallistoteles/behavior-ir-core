"""Preserve a closed quota-stopped archive and gzip verified historical indexes."""
import gzip,hashlib,io,json,os,stat,subprocess,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
sha=lambda raw:hashlib.sha256(raw).hexdigest()
base='8b398c30b1eec0bcb63f12cd9873267b2b927719'
def load(path):return json.loads(read(guarded(path)))
def verify_archive(path,m):
 raw=read(guarded(path));assert (len(raw),sha(raw))==(m['archive_bytes'],m['archive_sha256'])
 with tarfile.open(guarded(path),'r:xz')as tar:
  assert tar.getnames()==[row['name']for row in m['members']]
  for row in m['members']:
   limit=row.get('file_limit_bytes',32*1024**2);assert limit in [32*1024**2,64*1024**2]
   h=hashlib.sha256();size=0
   with tar.extractfile(row['name'])as stream:
    for block in iter(lambda:stream.read(65536),b''):
     size+=len(block);assert size<=limit;h.update(block)
   assert (size,h.hexdigest())==(row['bytes'],row['sha256'])
def qualify_closed(run):
 r=load(E/run/'receipt.json');a=load(E/(run+'-source-after.json'))
 assert r['tree_empty']is True and r['group_empty']is True and r['leftovers_killed']is False and a['source_unchanged']is True
 return r,a
receipt,after=qualify_closed('read-model-retain001')
assert receipt['exit_code']==0 and receipt['stop_reason']=='ArtifactGrowthLimit'
old=guarded(E/'read-model-pilot-001');private=guarded(P/'read-model-retention/read-model-retain001');saved=guarded(private/'failed-output');saved.mkdir(mode=0o700,exist_ok=False)
m=load(old/'manifest.json');verify_archive(old/'inputs.tar.xz',m);verify_archive(private/'inputs.tar.xz',m)
assert read(old/'inputs.tar.xz')==read(private/'inputs.tar.xz')
moved=[]
for path,target in [(old/'inputs.tar.xz',private/'inputs.tar.xz'),(old/'manifest.json',saved/'manifest.json'),(E/'read-model-001.json',saved/'result-index.json')]:
 path=guarded(path);target=guarded(target);st=path.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid()
 raw=read(path)
 if not target.exists():target.write_bytes(raw);os.chmod(target,stat.S_IMODE(st.st_mode))
 assert read(target)==raw
 moved.append({'path':str(path),'preserved_path':str(target),'bytes':len(raw),'sha256':sha(raw),'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid})
rows=[]
def prepare_gzip(path,kind,closed_run=None):
 path=guarded(path);st=path.lstat();assert stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid()
 raw=read(path);rel=str(path.relative_to(R));published=subprocess.check_output(['git','show',base+':'+rel],cwd=R);assert raw==published
 target=guarded(path.with_suffix(path.suffix+'.gz'));assert not target.exists()
 encoded=gzip.compress(raw,compresslevel=9,mtime=0);target.write_bytes(encoded);os.chmod(target,stat.S_IMODE(st.st_mode))
 with gzip.GzipFile(fileobj=io.BytesIO(read(target)))as stream:decoded=stream.read(32*1024**2+1)
 assert decoded==raw
 rows.append({'path':rel,'gzip_path':str(target.relative_to(R)),'bytes':len(raw),'sha256':sha(raw),'gzip_bytes':len(encoded),'gzip_sha256':sha(encoded),'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'published_source_commit':base,'kind':kind,'closed_run':closed_run})
for name in ['transition-model-pilot-001','constructed-history-pilot-001','publication-check-pilot-001','relational-model-pilot-001','reference-model-pilot-001']:
 path=guarded(E/name/'manifest.json');m=load(path);verify_archive(E/name/'inputs.tar.xz',m)
 prepare_gzip(path,'verified complete published archive manifest')
current=load(E/'current-native-quality-015.json')['files_manifest']['path'];seen=set()
for n in [12,13,14]:
 q=load(E/f'current-native-quality-{n:03}.json');ref=q['files_manifest'];path=guarded(E/ref['path'])
 assert ref['path']!=current
 if str(path)in seen:continue
 seen.add(str(path));raw=read(path);assert (len(raw),sha(raw))==(ref['bytes'],ref['sha256'])
 # The quality certificate names the exact closed gate owning this inventory.
 run=q.get('run') or q.get('run_id') or q.get('canonical_run')
 assert isinstance(run,str),(n,list(q));r,a=qualify_closed(run);assert r['exit_code']==0 and r['stop_reason']is None
 assert all(a['manifest'][k]==ref[k]for k in ['path','bytes','sha256'])
 prepare_gzip(path,'closed historical native source inventory',run)
gzip_path=guarded(P/'read-model-checks/proof1/check/export-roots/stdout.txt.gz')
with gzip.GzipFile(fileobj=io.BytesIO(read(gzip_path)))as stream:raw=stream.read(32*1024**2+1)
assert len(raw)==30094094 and sha(raw)=='24414b6f8fe44352c43cd2b9583c3aa37aee0ffea961f0d0bf720b65a6ca33e6'
positive=guarded(P/'read-model-checks/proof2/check/export-roots/stdout.txt');assert read(positive)==raw
restored=guarded(gzip_path.with_suffix(''));assert not restored.exists()
plan={'format':'core038.closed-retention-and-index-preservation.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'failed_run':'read-model-retain001','failed_receipt_sha256':sha(read(E/'read-model-retain001/receipt.json')),'moved':moved,'gzip_rows':rows,'restored_raw_export':{'path':str(restored),'bytes':len(raw),'sha256':sha(raw),'same_as':str(positive),'derived_gzip_preserved':str(gzip_path)},'restoration':'Restore every original raw index path from complete gzip, verifying recorded bytes/SHA/mode/current owner, before any historical consumer. Closed failed retention output remains complete at the private paths with its original quota failure. The failed proof001 raw transport is restored byte-for-byte; the derived gzip remains private and may be omitted from future archives in favor of its complete original raw transport.'}
p=guarded(E/'cleanup149-plan.json');assert not p.exists();p.write_text(json.dumps(plan,indent=2)+'\n')
for row in moved:
 path=guarded(Path(row['path']));assert sha(read(path))==row['sha256'] and sha(read(guarded(Path(row['preserved_path']))))==row['sha256'];path.unlink()
old.rmdir()
for row in rows:
 path=guarded(R/row['path']);assert sha(read(path))==row['sha256'];path.unlink()
os.link(positive,restored);assert read(restored)==raw
out={'format':'core038.closed-retention-and-index-preservation-result.v1','failed_archive_bytes_preserved':8070944,'original_indexes_gzipped':len(rows),'index_bytes_reclaimed':sum(row['bytes']-row['gzip_bytes']for row in rows),'all_original_bytes_preserved':True,'original_failed_outcomes_unchanged':True}
guarded(E/'cleanup149-manifest.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out))
