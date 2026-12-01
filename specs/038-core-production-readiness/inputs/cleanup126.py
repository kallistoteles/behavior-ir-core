"""Losslessly archive four closed reproducible Rust library cache files before reclamation."""
import hashlib,json,lzma,os,stat,subprocess,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
sha=lambda raw:hashlib.sha256(raw).hexdigest()
py='/nix/store/15120b86w96z11g40jksih7vmr49pqzb-python3-3.13.15-env/bin/python3'
run='canonical-034'
rr=read(guarded(E/run/'receipt.json'));aa=read(guarded(E/(run+'-source-after.json')))
require_closed(json.loads(rr),json.loads(aa),{0})
subprocess.run([py,'-B',str(F/'inputs/verify_publication040.py'),'after'],cwd=R,check=True)
out=guarded(E/'cleanup126-rlibs');out.mkdir(mode=0o700,exist_ok=False)
rows=[]
for name in ['libbehavior_core-706673da08de5804.rlib','libbehavior_core-5f25fef5c1d68cfa.rlib','libbehavior_core-35a972cc77e50319.rlib','libbehavior_core-1f4d2c7057686234.rlib']:
 path=guarded(P/'target/debug/deps'/name);st=path.lstat();raw=read(path)
 assert stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==os.getuid()
 rows.append({'path':str(path),'bytes':len(raw),'sha256':sha(raw),'member':sha(raw)+'.payload','mode':stat.S_IMODE(st.st_mode),'uid':st.st_uid,'gid':st.st_gid,'inode':st.st_ino,'device':st.st_dev,'allocated_bytes':st.st_blocks*512})
archive=guarded(out/'inputs.tar.xz')
class Limited:
 def __init__(self,stream):self.stream=stream;self.count=0
 def write(self,raw):
  if self.count+len(raw)>16*1024**2:raise ValueError('Cleanup126ArchiveLimitBeforeReclamation')
  count=self.stream.write(raw);self.count+=count;return count
 def flush(self):self.stream.flush()
with archive.open('wb') as stream:
 limited=Limited(stream)
 with lzma.LZMAFile(limited,'w',preset=3) as compressed:
  with tarfile.open(fileobj=compressed,mode='w|') as tar:
   for row in rows:
    info=tarfile.TarInfo(row['member']);info.size=row['bytes'];info.mode=0o600;info.mtime=0
    with guarded(Path(row['path'])).open('rb') as source:tar.addfile(info,source)
with tarfile.open(archive,'r:xz') as tar:
 assert tar.getnames()==[row['member'] for row in rows]
 for row in rows:
  with tar.extractfile(row['member']) as stream:raw=stream.read(32*1024**2+1)
  assert (len(raw),sha(raw))==(row['bytes'],row['sha256'])
for row in rows:
 path=guarded(Path(row['path']));st=path.lstat()
 assert (st.st_ino,st.st_dev,st.st_nlink)==(row['inode'],row['device'],1)
 assert sha(read(path))==row['sha256'] and stat.S_IMODE(st.st_mode)==row['mode']
archive_raw=read(archive)
manifest={'format':'core038.closed-rlib-reclamation.v1','controller_sha256':sha(read(guarded(Path(__file__)))),'rows':rows,'archive_bytes':len(archive_raw),'archive_sha256':sha(archive_raw),'closure_receipt_sha256':sha(rr),'closure_source_after_sha256':sha(aa),'restoration':'Restore each complete archive member to its recorded path and mode/owner before an old raw-path consumer. Cargo may otherwise rebuild this reproducible cache from retained locked sources/tools. Published normal applications and benchmark remain present and are verified before/after. No semantic source, proof export, failed MIR, parameter material or SDK is removed.','scope':'Four explicitly named single-link regular owned Rust library cache files only. Every byte is archived and verified, and this ledger precedes unlink. Run outcomes remain unchanged.'}
guarded(out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
for row in rows:
 path=guarded(Path(row['path']));assert path.lstat().st_ino==row['inode'] and sha(read(path))==row['sha256'];path.unlink()
subprocess.run([py,'-B',str(F/'inputs/verify_publication040.py'),'after'],cwd=R,check=True)
result={'format':'core038.closed-rlib-reclamation-result.v1','manifest_sha256':sha(read(guarded(out/'manifest.json'))),'files_reclaimed':len(rows),'allocated_bytes_reclaimed':sum(row['allocated_bytes'] for row in rows),'archive_bytes':len(archive_raw),'all_original_bytes_retained':True,'normal_native_source_applications_and_benchmark_unchanged':True}
guarded(out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
ledger=guarded(E/'ARCHIVE.md');ledger.write_text(read(ledger).decode()+'\nCleanup126 archives and verifies four complete closed Rust library cache files before reclaiming their single-link copies. cleanup126-rlibs/manifest.json records every original byte/hash/path/mode/owner and restoration instruction; result.json records reclamation. Normal source/applications/benchmark are rechecked before/after. Restore before old raw-library consumers. Protected parameters, SDK and unique failed MIR remain untouched.\n')
print(json.dumps(result))
