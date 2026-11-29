"""Reuse only hash-checked locked crate archives/index entries, without writing old caches."""
import hashlib,json,sys,tarfile,tomllib
from pathlib import Path
sys.dont_write_bytecode=True
R=Path('/data/repos/behavior-ir-core-033');sys.path.insert(0,str(R/'experiments/kernel037'))
from runner import F,read,guarded,guard_owned_path
P=Path('/var/tmp/behavior-ir-core036-v2/w038')
def main():
 old=Path('/var/tmp/behavior-ir-core036-v2/w001/cargo/registry');new=P/'cargo-home/registry';suffix='index.crates.io-1949cf8c6b5b557f';packages={};locks=[]
 for rel in ['Cargo.lock','consumer/Cargo.lock']:
  b=read(R/rel);locks.append({'path':rel,'sha256':hashlib.sha256(b).hexdigest()})
  for pkg in tomllib.loads(b.decode())['package']:
   if pkg.get('source','').startswith('registry+'):
    if pkg['source']!='registry+https://github.com/rust-lang/crates.io-index':raise ValueError('Registry')
    packages[(pkg['name'],pkg['version'])]=pkg['checksum']
 total=0
 for (name,version),expected in sorted(packages.items()):
  rel=Path('cache')/suffix/(name+'-'+version+'.crate');src=guarded(old/rel);b=read(src)
  if hashlib.sha256(b).hexdigest()!=expected:raise ValueError('LockedArchiveHash')
  with tarfile.open(src,'r:gz') as tar:
   count=expanded=0
   for member in tar:
    guard_owned_path(Path(member.name));count+=1;expanded+=member.size
    if count>100000 or expanded>128*1024**2 or Path(member.name).is_absolute() or '..' in Path(member.name).parts:raise ValueError('CrateArchiveBounds')
  dst=guarded(new/rel);dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b);total+=len(b)
  prefix=('1' if len(name)==1 else '2' if len(name)==2 else '3/'+name[0] if len(name)==3 else name[:2]+'/'+name[2:4])
  rel=Path('index')/suffix/'.cache'/prefix/name;src=guarded(old/rel);dst=guarded(new/rel);dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(read(src))
 rel=Path('index')/suffix/'config.json';dst=guarded(new/rel);dst.write_bytes(read(old/rel))
 (P/'native-cache-result.json').write_text(json.dumps({'format':'core037.locked-cache-reuse.v1','locks':locks,'archives':len(packages),'compressed_archive_bytes':total,'no_network':True,'old_cache_unchanged':True,'protected_archive_member_names_checked':True},sort_keys=True)+'\n')
 print('Verified local locked archives',len(packages),'bytes',total)
if __name__=='__main__':main()
