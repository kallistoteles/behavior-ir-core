"""Reclaim selected closed raw proof-cache paths after verifying their complete published archives."""
import gzip,hashlib,io,json,os,stat,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
sha=lambda raw:hashlib.sha256(raw).hexdigest()
def load(path):
 path=guarded(path)
 if not path.exists():path=guarded(path.with_name(path.name+'.gz'))
 raw=read(path)
 if path.suffix=='.gz':
  with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:raw=stream.read(32*1024**2+1)
 assert len(raw)<=32*1024**2
 return raw,json.loads(raw)
rows=[];closures=[];inodes={};archives=[]
for label in ['typing-representation-001','typing-support-001','typing-operands-001']:
 indexraw,index=load(E/(label+'.json'));bound=index['archive']
 mp=guarded(F/bound['manifest']['path']);mr,m=load(mp);assert sha(mr)==bound['manifest']['sha256']
 ap=guarded(F/bound['payload']['path']);ar=read(ap)
 assert (len(ar),sha(ar))==(m['archive_bytes'],m['archive_sha256'])==(bound['payload']['bytes'],bound['payload']['sha256'])
 entries={r['private_path']:r for r in m['entries']}
 archives.append({'manifest':str(mp),'manifest_sha256':sha(mr),'manifest_storage':'raw or bounded standard gzip','archive':str(ap),'archive_bytes':len(ar),'archive_sha256':sha(ar),'published_index_sha256':sha(indexraw),'published_index':label+'.json'})
 with tarfile.open(ap,'r:xz') as tar:
  for check in index['positive_checks']:
   case,run=check['work'],check['run']
   assert case.replace('-','').isalnum() and run.replace('-','').isalnum()
   rr,r=load(E/run/'receipt.json');aa,a=load(E/(run+'-source-after.json'));require_closed(r,a,{0});closures.append({'run':run,'receipt_sha256':sha(rr),'source_after_sha256':sha(aa)})
   for suffix in ['check/export-roots/stdout.txt','check/wrong-root-proof.jsonl']:
    path=guarded(P/'typing-proofs'/case/suffix)
    if not path.exists():continue
    entry=entries[str(path.relative_to(P))];st=path.lstat();raw=read(path)
    assert stat.S_ISREG(st.st_mode) and st.st_uid==os.getuid() and entry['environment_scoped'] is False
    assert (len(raw),sha(raw))==(entry['private_bytes'],entry['private_sha256'])==(entry['decoded_bytes'],entry['decoded_sha256'])
    with tar.extractfile(entry['archive_member']) as stream:payload=stream.read(32*1024**2+1)
    assert payload==raw
    key=(st.st_dev,st.st_ino);inodes.setdefault(key,{'links':st.st_nlink,'paths':0,'allocated':st.st_blocks*512})['paths']+=1
    rows.append({'path':str(path),'bytes':len(raw),'sha256':sha(raw),'archive':str(ap),'archive_member':entry['archive_member'],'mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'inode':st.st_ino,'device':st.st_dev,'nlink':st.st_nlink})
skipped=[r for r in rows if inodes[(r['device'],r['inode'])]['links']!=inodes[(r['device'],r['inode'])]['paths']]
rows=[r for r in rows if r not in skipped]
inodes={k:v for k,v in inodes.items() if v['links']==v['paths']}
assert rows and all(v['links']==v['paths'] for v in inodes.values())
plan=guarded(E/'cleanup135-plan.json');result=guarded(E/'cleanup135-manifest.json');assert not plan.exists() and not result.exists()
plan.write_text(json.dumps({'format':'core038.archived-proof-cache-reclamation.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'rows':rows,'unreclaimed_external_links':skipped,'archives':archives,'closures':closures,'restoration':'Before any historical raw-path consumer, restore each exact archive member to its recorded path, mode and owner; verify bytes and SHA. Every full good and deliberately invalid exported proof remains available in the original published standard archive. Original proof outcomes and source/tool records remain unchanged. Only these selected closed reproducible raw cache paths are removed; no semantic source, parameter material, SDK, unique failed MIR or native application is accessed.'},indent=2)+'\n')
for row in rows:
 path=guarded(Path(row['path']));st=path.lstat();assert st.st_ino==row['inode'] and st.st_dev==row['device'] and sha(read(path))==row['sha256']
 assert (st.st_uid,st.st_gid,stat.S_IMODE(st.st_mode))==(row['uid'],row['gid'],row['mode']);path.unlink()
for row in archives:
 assert sha(read(guarded(Path(row['archive']))))==row['archive_sha256'] and sha(load(guarded(Path(row['manifest'])))[0])==row['manifest_sha256']
value={'format':'core038.archived-proof-cache-reclamation-result.v1','plan_sha256':sha(read(plan)),'raw_paths_reclaimed':len(rows),'unique_inodes_reclaimed':len(inodes),'allocated_bytes_reclaimed':sum(v['allocated']for v in inodes.values()),'all_original_bytes_retained_in_published_archives':True}
result.write_text(json.dumps(value,indent=2)+'\n')
ledger=guarded(E/'ARCHIVE.md');ledger.write_text(read(ledger).decode()+'\nCleanup135 verifies the complete published016–018 archives before reclaiming selected closed raw proof-cache paths. Restore every exact member/path/mode/owner from cleanup135-plan.json before a historical raw-path consumer. Full valid and deliberately invalid proof terms, source identities and original outcomes remain unchanged in the standard archives.\n')
print(json.dumps(value))
