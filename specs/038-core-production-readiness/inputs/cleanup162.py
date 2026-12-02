"""Preserve a failed publication and gzip four closed historical gate receipts."""
import gzip,hashlib,io,json,os,stat,subprocess,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def load(p):return json.loads(read(guarded(p)))
run='single-migration-model-retain001';r=load(E/run/'receipt.json');a=load(E/(run+'-source-after.json'))
assert r['exit_code']==0 and r['stop_reason']=='ArtifactGrowthLimit' and r['leftovers_killed']is False and r['tree_empty']is True and r['group_empty']is True and a['source_unchanged']is True
out=guarded(E/'single-migration-model-pilot-001');stage=guarded(P/'single-migration-model-retention'/run)
m=load(out/'manifest.json');archive=guarded(out/'inputs.tar.xz');raw=read(archive)
assert (len(raw),sha(raw))==(m['archive_bytes'],m['archive_sha256'])and raw==read(guarded(stage/'inputs.tar.xz'))
with tarfile.open(archive,'r:xz')as tar:
 assert tar.getnames()==[row['name']for row in m['members']]
 for row in m['members']:
  assert row['bytes']<=32*1024**2
  h=hashlib.sha256();size=0
  with tar.extractfile(row['name'])as stream:
   for block in iter(lambda:stream.read(65536),b''):size+=len(block);assert size<=32*1024**2;h.update(block)
  assert (size,h.hexdigest())==(row['bytes'],row['sha256'])
saved=guarded(stage/'failed-output');saved.mkdir(mode=0o700,exist_ok=False);moved=[]
for path,target in [(archive,stage/'inputs.tar.xz'),(out/'manifest.json',saved/'manifest.json'),(E/'single-migration-model-001.json',saved/'result-index.json')]:
 path=guarded(path);target=guarded(target);st=path.lstat();assert stat.S_ISREG(st.st_mode)and st.st_uid==os.getuid();raw=read(path)
 if not target.exists():target.write_bytes(raw);os.chmod(target,stat.S_IMODE(st.st_mode))
 assert read(target)==raw
 moved.append({'path':str(path),'preserved_path':str(target),'bytes':len(raw),'sha256':sha(raw),'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid})
private=guarded(P/'cleanup-ledgers162');private.mkdir(mode=0o700,exist_ok=False);rows=[];base='a07057fb33a92f79109655a54ef7565fbc414123'
for name in ['canonical-012','canonical-017','canonical-018','canonical-023']:
 path=guarded(E/name/'receipt.json');ap=guarded(E/(name+'-source-after.json'));raw=read(path);after=read(ap);require_closed(json.loads(raw),json.loads(after),{0})
 relative=str(path.relative_to(R));assert raw==subprocess.check_output(['git','show',base+':'+relative],cwd=R)
 st=path.lstat();assert stat.S_ISREG(st.st_mode)and st.st_uid==os.getuid()
 target=guarded(path.with_suffix('.json.gz'));assert not target.exists();encoded=gzip.compress(raw,compresslevel=9,mtime=0)
 with gzip.GzipFile(fileobj=io.BytesIO(encoded))as stream:decoded=stream.read(32*1024**2+1)
 assert decoded==raw
 prepared=guarded(private/(name+'.json.gz'));prepared.write_bytes(encoded)
 rows.append({'path':relative,'gzip_path':str(target.relative_to(R)),'prepared':str(prepared),'bytes':len(raw),'sha256':sha(raw),'gzip_bytes':len(encoded),'gzip_sha256':sha(encoded),'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'published_source_commit':base,'closed_source_after_sha256':sha(after)})
plan={'format':'core038.failed-publication-historical-receipt-preservation.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'failed_run':run,'failed_receipt_sha256':sha(read(guarded(E/run/'receipt.json'))),'moved':moved,'gzip_rows':rows,'restoration':'Restore every historical receipt raw path from complete standard gzip with its exact bytes/SHA/mode/current owner before its consumer. Failed retention output remains complete at the recorded private paths and keeps its ArtifactGrowthLimit failure. Current canonical034/quality015, source indexes, native applications, SDK, MIR and protected parameter artifacts are untouched.'}
pp=guarded(private/'plan.json');pp.write_text(json.dumps(plan,indent=2)+'\n')
for row in moved:
 path=guarded(Path(row['path']));assert sha(read(path))==row['sha256']and sha(read(guarded(Path(row['preserved_path']))))==row['sha256'];path.unlink()
out.rmdir()
for row in rows:
 path=guarded(R/row['path']);target=guarded(R/row['gzip_path']);assert sha(read(path))==row['sha256']
 target.write_bytes(read(guarded(Path(row['prepared']))));os.chmod(target,row['mode'])
 with gzip.GzipFile(fileobj=io.BytesIO(read(target)))as stream:decoded=stream.read(32*1024**2+1)
 assert (len(decoded),sha(decoded))==(row['bytes'],row['sha256']);path.unlink()
guarded(E/'cleanup162-plan.json').write_bytes(read(pp))
result={'format':'core038.failed-publication-historical-receipt-preservation-result.v1','plan_sha256':sha(read(pp)),'failed_archive_bytes_preserved':m['archive_bytes'],'historical_receipts_gzipped':len(rows),'historical_bytes_reclaimed':sum(row['bytes']-row['gzip_bytes']for row in rows),'all_original_bytes_preserved':True,'failed_outcomes_unchanged':True}
guarded(E/'cleanup162-manifest.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
