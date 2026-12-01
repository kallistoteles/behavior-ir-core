"""Qualified closed artifact deduplication and exact lossless receipt/source gzip."""
import gzip,hashlib,json,os,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/"specs/038-core-production-readiness";E=F/"evidence";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
sys.path[:0]=[str(R/"experiments/kernel037"),str(F/"inputs")]
from runner import guarded,read
S=P/"cleanup088"
def sha(b):return hashlib.sha256(b).hexdigest()
def closed(run):
 r=json.loads(read(E/run/'receipt.json'));a=json.loads(read(E/(run+'-source-after.json')))
 if r.get('format')!='core036.resource.v2' or r.get('tree_empty') is not True or r.get('group_empty') is not True or r.get('leftovers_killed') is not False or a.get('source_unchanged') is not True:raise ValueError('CleanupUnclosed:'+run)
 return r,a
def main():
 mode=sys.argv[1]
 if mode=='qualify':
  guarded(S).mkdir(mode=0o700,exist_ok=False)
  canonical=guarded(E/'boundary-green/source-context/recorder.py');data=read(canonical);st=canonical.stat()
  if len(data)!=50350 or sha(data)!='356ff1cdd38f15bf88c1dbc53ab30f5433ba562a8c635f6bf5a18483141aaeab':raise ValueError('CleanupCanonicalIdentity')
  links=[]
  for child in sorted(guarded(E).iterdir()):
   if any(x in {'parameters.bin','compression_prover_key.bin'} for x in child.parts):continue
   child=guarded(child)
   if not child.is_dir():continue
   run=child.name
   receipt=guarded(child/'receipt.json');after=guarded(E/(run+'-source-after.json'));p=guarded(child/'source-context/recorder.py')
   if not receipt.is_file() or not after.is_file() or not p.is_file():continue
   try:r,a=closed(run)
   except ValueError:continue
   current=p.stat()
   if (current.st_dev,current.st_ino)==(st.st_dev,st.st_ino):continue
   if current.st_nlink!=1 or current.st_dev!=st.st_dev or stat.S_IMODE(current.st_mode)!=stat.S_IMODE(st.st_mode) or current.st_uid!=st.st_uid or current.st_gid!=st.st_gid:continue
   b=read(p)
   if b!=data:continue
   links.append({'path':str(p.relative_to(F)),'bytes':len(b),'sha256':sha(b),'mode':stat.S_IMODE(current.st_mode),'inode_before':current.st_ino,'device':current.st_dev})
  raw_paths=[E/('canonical-'+n)/'receipt.json' for n in ['019','020','022','024','025']]
  protected={'source-inputs-6ba434066f966b0e46dc7bba87564a18f7c64916d251666df10202b2ba647611.json','source-inputs-388290.json','source-inputs-8511c4.json','source-inputs-97eb9207.json','source-inputs-6c940.json'}
  active=json.loads(read(E/'candidate-endpoint033-build001-source-after.json'))['manifest']['path'];protected.add(active)
  for run in ['candidate-reuse-green001','candidate-reuse-scoped001','candidate-reuse-scoped002','invocation-reuse-scoped001','invocation-ld8-hash-red001']:
   r,a=closed(run);assert r['exit_code']!=0;name=a['manifest']['path']
   if name not in protected and not name.startswith(('source-inputs-388290','source-inputs-8511c4','source-inputs-97eb9207','source-inputs-6c940')):raw_paths.append(E/name)
  archives=[];seen=set()
  for p in raw_paths:
   p=guarded(p)
   if p in seen:continue
   seen.add(p)
   if p.name=='receipt.json':closed(p.parent.name)
   target=guarded(p.with_name(p.name+'.gz'))
   if target.exists():raise ValueError('CleanupArchiveExists:'+str(target))
   b=read(p);encoded=gzip.compress(b,mtime=0)
   if gzip.decompress(encoded)!=b:raise ValueError('CleanupRoundtrip')
   backup=guarded(S/'raw'/p.relative_to(F));backup.parent.mkdir(mode=0o700,parents=True,exist_ok=True);backup.write_bytes(b);backup.chmod(stat.S_IMODE(p.stat().st_mode))
   packed=guarded(S/'packed'/p.relative_to(F));packed.parent.mkdir(mode=0o700,parents=True,exist_ok=True);packed.write_bytes(encoded)
   archives.append({'path':str(p.relative_to(F)),'gzip_path':str(target.relative_to(F)),'bytes':len(b),'sha256':sha(b),'gzip_bytes':len(encoded),'gzip_sha256':sha(encoded),'mode':stat.S_IMODE(p.stat().st_mode),'backup':str(backup)})
  value={'format':'core038.qualified-artifact-cleanup088.v1','canonical':str(canonical.relative_to(F)),'links':links,'archives':archives,'controller_sha256':sha(read(Path(__file__))),'scope':'Closed owned snapshots only; identical bytes/modes preserved as hardlinks. Closed historical receipts and failed-version source inventories remain exact standard gzip with complete original bytes/statuses and private raw backups. Current candidate source manifest and protected canonical/proof anchors remain raw. No source, unique failed MIR or protected parameter artifact is changed.'}
  guarded(S/'plan.json').write_text(json.dumps(value,indent=2)+'\n');print(json.dumps({'mode':mode,'links':len(links),'gzip_files':len(archives),'gzip_saved_bytes':sum(r['bytes']-r['gzip_bytes'] for r in archives)}))
 elif mode=='apply':
  closed('cleanup088-qualify');value=json.loads(read(S/'plan.json'))
  if value['controller_sha256']!=sha(read(Path(__file__))):raise ValueError('CleanupControllerChanged')
  canonical=guarded(F/value['canonical']);inodes=set();saved=0
  for row in value['links']:
   p=guarded(F/row['path']);b=read(p);st=p.stat()
   if len(b)!=row['bytes'] or sha(b)!=row['sha256'] or stat.S_IMODE(st.st_mode)!=row['mode']:raise ValueError('CleanupInputChanged')
   temp=guarded(p.with_name(p.name+'.cleanup088'));os.link(canonical,temp);os.replace(temp,p)
   identity=(st.st_dev,st.st_ino)
   if identity not in inodes:inodes.add(identity);saved+=st.st_size
   if read(p)!=b or stat.S_IMODE(p.stat().st_mode)!=row['mode']:raise ValueError('CleanupLinkVerification')
  for row in value['archives']:
   p=guarded(F/row['path']);target=guarded(F/row['gzip_path']);b=read(p);encoded=read(S/'packed'/p.relative_to(F));backup=read(Path(row['backup']))
   if len(b)!=row['bytes'] or sha(b)!=row['sha256'] or backup!=b or sha(encoded)!=row['gzip_sha256'] or gzip.decompress(encoded)!=b:raise ValueError('CleanupArchiveInputChanged')
   target.write_bytes(encoded);target.chmod(row['mode'])
   if gzip.decompress(read(target))!=b:raise ValueError('CleanupArchivePublication')
   p.unlink()
  value['link_apparent_unique_bytes_reclaimed']=saved;value['gzip_bytes_reclaimed']=sum(r['bytes']-r['gzip_bytes'] for r in value['archives'])
  guarded(E/'cleanup088-manifest.json').write_text(json.dumps(value,indent=2)+'\n')
  p=guarded(E/'ARCHIVE.md');p.write_bytes(read(p)+b'\nCleanup087 shares further closed identical recorder snapshots and losslessly gzip-archives the historical receipts/failed-version source inventories listed in cleanup088-manifest.json. Every original byte, mode and status is preserved; private raw backups are bound. Restore exact original filenames/bytes (or decode into owned staging) before historical consumers expecting raw paths. Current candidate and protected raw proof/canonical anchors remain unchanged. Never modify hardlink aliases in place.\n')
  print(json.dumps({'mode':mode,'link_bytes_reclaimed':saved,'gzip_bytes_reclaimed':value['gzip_bytes_reclaimed']}))
 else:raise ValueError('CleanupMode')
if __name__=='__main__':main()
