"""Restore the complete existing publisher SDK once; leave old SDK/evidence intact."""
import hashlib,json,os,subprocess,sys,tarfile
from pathlib import Path
sys.dont_write_bytecode=True
# Also works from the immutable per-step snapshot.
R=Path('/data/repos/behavior-ir-core-033');sys.path.insert(0,str(R/'experiments/kernel037'))
from runner import guarded,read,guard_owned_path
from lean_analysis_install import PacedArchiveReader
from rust_analysis_install import executable_sections
from analysis_runtime_probe import interpreter
P=Path('/var/tmp/behavior-ir-core036-v2/w038')
F=R/'specs/037-native-kernel-exactness';I=F/'inputs/recovery-001'
def digest(p):
 p=guarded(p);h=hashlib.sha256()
 with p.open('rb') as f:
  while chunk:=f.read(1024**2):h.update(chunk)
 return h.hexdigest()
def main():
 c=json.loads(read(I/'install.json'));archive=guarded(c['archive'])
 if archive.stat().st_size!=c['archive_bytes'] or digest(archive)!=c['archive_sha256']:raise ValueError('ArchiveIdentity')
 for tool in c['tools'].values():
  if digest(tool['path'])!=tool['sha256']:raise ValueError('ToolIdentity')
 target=guarded(P/'sdk');target.mkdir(exist_ok=False)
 proc=subprocess.Popen([c['tools']['zstd']['path'],'-d','-c',str(archive)],stdout=subprocess.PIPE)
 count=total=0
 try:
  with tarfile.open(fileobj=PacedArchiveReader(proc.stdout),mode='r|') as tar:
   for member in tar:
    name=Path(member.name);guard_owned_path(target/name)
    count+=1;total+=member.size
    if count>c['members'] or total>c['expanded_bytes'] or name.is_absolute() or '..' in name.parts or member.size>1024**3:raise ValueError('ArchiveBounds')
    if member.issym() or member.islnk():guard_owned_path(target/member.linkname)
    tar.extract(member,target,filter='data')
 finally:
  proc.stdout.close();code=proc.wait(timeout=30)
 if code or count!=c['members'] or total!=c['expanded_bytes']:raise ValueError('ArchiveExpansion')
 sdk=target/'lean-4.36.0-rc2-linux';libs=[str(sdk/'lib/lean'),str(sdk/'lib'),*c['library_directories']];patched=[];seen=set()
 for p in sorted((sdk/'bin').iterdir()):
  guard_owned_path(p);p=guard_owned_path(p.resolve(strict=True))
  if not p.is_relative_to(sdk) or not p.is_file():raise ValueError('BinaryEscape')
  if p in seen:continue
  seen.add(p)
  with p.open('rb') as f:magic=f.read(4)
  if magic!=b'\x7fELF':continue
  before=executable_sections(p);original=digest(p)
  if interpreter(p) is not None:
   subprocess.run([c['tools']['patchelf']['path'],'--set-interpreter',c['loader'],'--set-rpath',os.pathsep.join(libs),str(p)],check=True,timeout=30)
  if before!=executable_sections(p):raise ValueError('ExecutableCodeChanged')
  patched.append({'path':str(p),'publisher_sha256':original,'sha256':digest(p),'executable_sections':before})
 result={'format':'core037.recovered-sdk.v1','sdk':str(sdk),'archive_sha256':c['archive_sha256'],'members':count,'expanded_bytes':total,'patched_binaries':patched,'environment':{'LEAN_SYSROOT':str(sdk),'LD_LIBRARY_PATH':os.pathsep.join(libs)},'scope':'Full publisher extraction and loader relocation only; source proofs not yet accepted'}
 (P/'sdk-result.json').write_text(json.dumps(result,sort_keys=True)+'\n');print(json.dumps({k:result[k] for k in ['sdk','members','expanded_bytes']}))
if __name__=='__main__':main()
