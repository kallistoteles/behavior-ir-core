"""Preserve published indexes and archived closed proof transports losslessly."""
import gzip,hashlib,io,json,os,stat,subprocess,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
sha=lambda raw:hashlib.sha256(raw).hexdigest()
base='a07057fb33a92f79109655a54ef7565fbc414123';limit=32*1024**2
def load(p):return json.loads(read(guarded(p)))
def decode(raw):
 with gzip.GzipFile(fileobj=io.BytesIO(raw))as stream:out=stream.read(limit+1)
 assert len(out)<=limit
 return out
indexes=[];proofs=[];inodes={};payloads={}
for name in ['operation-typing-pilot-001','read-model-pilot-001','migration-model-pilot-001']:
 manifest=guarded(E/name/('manifest.json.gz'if name=='operation-typing-pilot-001'else'manifest.json'))
 raw=read(manifest);relative=str(manifest.relative_to(R));assert raw==subprocess.check_output(['git','show',base+':'+relative],cwd=R)
 mr=decode(raw)if manifest.suffix=='.gz'else raw;m=json.loads(mr)
 archive=guarded(E/name/'inputs.tar.xz');ar=read(archive);assert (len(ar),sha(ar))==(m['archive_bytes'],m['archive_sha256'])
 with tarfile.open(archive,'r:xz')as tar:
  assert tar.getnames()==[row['name']for row in m['members']]
  for row in m['members']:
   assert row['bytes']<=limit
   h=hashlib.sha256();size=0
   with tar.extractfile(row['name'])as stream:
    for block in iter(lambda:stream.read(65536),b''):size+=len(block);assert size<=limit;h.update(block)
   assert (size,h.hexdigest())==(row['bytes'],row['sha256'])
  subjects={row['work']:row['run']for row in m['subjects']};closures={row['run']:row for row in m['closures']}
  for entry in m['entries']:
   parts=Path(entry['path']).parts
   if any(x in ['parameters.bin','compression_prover_key.bin']for x in parts):continue
   if not entry['path'].endswith(('/export-roots/stdout.txt','/wrong-root-proof.jsonl')):continue
   path=Path(entry['path'])
   allowed=[P/'operation-typing-checks',P/'migration-model-checks']
   roots=[root for root in allowed if path.is_relative_to(root)]
   if len(roots)!=1:continue
   work=path.relative_to(roots[0]).parts[0];run=subjects[work];closure=closures[run]
   rr=read(guarded(E/run/'receipt.json'));aa=read(guarded(E/(run+'-source-after.json')));r,a=json.loads(rr),json.loads(aa)
   assert sha(rr)==closure['receipt_sha256']and sha(aa)==closure['source_after_sha256']
   assert r['tree_empty']is True and r['group_empty']is True and a['source_unchanged']is True
   path=guarded(path)
   if not path.exists():continue
   st=path.lstat();assert stat.S_ISREG(st.st_mode)and st.st_uid==os.getuid()and st.st_size<=limit
   value=read(path);assert (len(value),sha(value))==(entry['bytes'],entry['sha256'])
   assert tar.extractfile(entry['archive_member']).read(limit+1)==value
   key=(st.st_dev,st.st_ino);group=inodes.setdefault(key,{'links':st.st_nlink,'paths':0,'allocated':st.st_blocks*512});group['paths']+=1
   proofs.append({'path':str(path),'bytes':len(value),'sha256':sha(value),'archive':str(archive),'archive_member':entry['archive_member'],'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'inode':st.st_ino,'device':st.st_dev,'nlink':st.st_nlink,'run':run,'exit_code':r['exit_code'],'stop_reason':r['stop_reason']})
 if manifest.suffix!='.gz':
  st=manifest.lstat();assert stat.S_ISREG(st.st_mode)and st.st_uid==os.getuid()
  target=guarded(manifest.with_suffix('.json.gz'));assert not target.exists();encoded=gzip.compress(mr,compresslevel=9,mtime=0);assert decode(encoded)==mr
  payloads[str(target)]=encoded
  indexes.append({'path':str(manifest),'gzip_path':str(target),'bytes':len(mr),'sha256':sha(mr),'gzip_bytes':len(encoded),'gzip_sha256':sha(encoded),'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'published_source_commit':base})
assert len(indexes)==2 and proofs
plan={'format':'core038.closed-published-proof-index-reclamation.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'indexes':indexes,'proofs':proofs,'restoration':'Before ANY historical raw-path consumer, restore full exact gzip index or standard tar proof member to its recorded path/mode/current owner and verify bytes/SHA. Original outcomes stay unchanged; compiled products are outside this scope. All complete proof terms and published archive payloads remain unchanged.'}
private=guarded(P/'cleanup-ledgers160');private.mkdir(mode=0o700,exist_ok=False)
pp=guarded(private/'plan.json');pp.write_text(json.dumps(plan,indent=2)+'\n')
for row in indexes:
 path=guarded(Path(row['path']));target=guarded(Path(row['gzip_path']));assert sha(read(path))==row['sha256']
 target.write_bytes(payloads[str(target)]);os.chmod(target,row['mode']);assert sha(decode(read(target)))==row['sha256'];path.unlink()
for row in proofs:
 path=guarded(Path(row['path']));st=path.lstat();assert (st.st_dev,st.st_ino,st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(row['device'],row['inode'],row['uid'],row['gid'],row['mode'])
 assert sha(read(path))==row['sha256'];path.unlink()
guarded(E/'cleanup160-plan.json').write_bytes(read(pp))
result={'format':'core038.closed-published-proof-index-reclamation-result.v1','plan_sha256':sha(read(pp)),'indexes_gzipped':len(indexes),'index_bytes_reclaimed':sum(r['bytes']-r['gzip_bytes']for r in indexes),'proof_paths_reclaimed':len(proofs),'proof_allocated_bytes_reclaimed':sum(v['allocated']for v in inodes.values()if v['paths']==v['links']),'all_original_bytes_retained':True,'original_outcomes_unchanged':True}
guarded(E/'cleanup160-manifest.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
