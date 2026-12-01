"""Reclaim one closed benchmark raw copy only after exact existing archive verification."""
import gzip,hashlib,io,json,os,stat,sys,tarfile
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037')]
from runner import read,guarded
sha=lambda b:hashlib.sha256(b).hexdigest()
blocked={'parameters.bin','compression_prover_key.bin'}
def load(p):
 p=guarded(p)
 if not p.exists():p=guarded(p.with_name(p.name+'.gz'))
 raw=read(p)
 if p.suffix=='.gz':
  with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:raw=stream.read(32*1024**2+1)
 if len(raw)>32*1024**2:raise ValueError('Cleanup114DecodeBound')
 return raw,json.loads(raw)
closures=[]
for n in ['invocation-endpoint031-cell-n256-h8','invocation-endpoint031-restart-n256-h8','invocation-endpoint031-compare001']:
 rr,r=load(E/n/'receipt.json');aa,a=load(E/(n+'-source-after.json'))
 assert r['exit_code']==0 and r['stop_reason'] is None and r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and a['source_unchanged']
 closures.append({'run':n,'receipt_sha256':sha(rr),'source_after_sha256':sha(aa)})
mr,m=load(E/'invocation-pilots-001/manifest.json.gz');_,anchor=load(E/'migration-response-sources-001/index.json')
bound=next(v for v in anchor['archives'] if v['manifest']=='evidence/invocation-pilots-001/manifest.json.gz')
assert sha(mr)==bound['decoded_manifest_sha256']
archive=guarded(E/'invocation-pilots-001/inputs.tar.xz');ar=read(archive)
assert len(ar)==m['archive_bytes']==bound['archive_bytes'] and sha(ar)==m['archive_sha256']==bound['archive_sha256']
prefix='tmp/endpoint-endpoint031-n256-h8/';root=guarded(P/prefix.rstrip('/'))
expected={v['private_path']:v for v in m['entries'] if v['private_path'].startswith(prefix)}
assert len(expected)==422
directories=[];files=[];seen=set()
def walk(p):
 if any(c in blocked for c in p.parts):raise ValueError('Cleanup114ProtectedPath')
 p=guarded(p);s=p.lstat();assert s.st_uid==os.getuid()
 if stat.S_ISDIR(s.st_mode):
  directories.append({'path':str(p.relative_to(P)),'mode':stat.S_IMODE(s.st_mode),'inode':s.st_ino,'device':s.st_dev})
  for child in sorted(p.iterdir()):
   if child.name in blocked:raise ValueError('Cleanup114ProtectedPath')
   walk(child)
 elif stat.S_ISREG(s.st_mode):
  assert s.st_nlink==1 and (s.st_dev,s.st_ino) not in seen;seen.add((s.st_dev,s.st_ino))
  rel=str(p.relative_to(P));v=expected[rel];raw=read(p)
  assert len(raw)==v['bytes'] and sha(raw)==v['sha256'] and stat.S_IMODE(s.st_mode)==v['mode']
  files.append({**v,'inode':s.st_ino,'device':s.st_dev,'allocated_bytes':s.st_blocks*512})
 else:raise ValueError('Cleanup114SpecialFile')
walk(root);assert {v['private_path'] for v in files}==set(expected)
wanted={v['archive_member'] for v in files};verified=set()
with tarfile.open(archive,'r:xz') as tar:
 for member in tar:
  if member.name not in wanted:continue
  assert member.name not in verified and member.isfile()
  with tar.extractfile(member) as stream:raw=stream.read(32*1024**2+1)
  assert len(raw)<=32*1024**2
  for v in files:
   if v['archive_member']==member.name:assert len(raw)==v['bytes'] and sha(raw)==v['sha256']
  verified.add(member.name)
assert verified==wanted
manifest={'format':'core038.closed-benchmark-raw-copy-cleanup.v1','root':str(root),
 'archive':str(archive.relative_to(F)),'archive_bytes':len(ar),'archive_sha256':sha(ar),
 'decoded_archive_manifest_sha256':sha(mr),'closure':closures,'files':files,'directories':directories,
 'bytes_reclaimed':sum(v['bytes'] for v in files),'allocated_bytes_reclaimed':sum(v['allocated_bytes'] for v in files),
 'controller_sha256':sha(read(guarded(Path(__file__)))),
 'restore':'Recreate these directories/modes in the original owned root; restore each private_path from its archive_member with the recorded full bytes/hash/mode. Verify every file before using historical raw-only consumers. Project summaries/binaries and the complete standard archive remain unchanged.',
 'scope':'Only the qualified closed endpoint031 n256/h8 raw output copy. Every original byte/mode/result is retained in the already verified standard archive. No native source, active benchmark, protected parameter artifact or unique failed MIR is accessed or removed.'}
ledger=guarded(E/'cleanup114-manifest.json');assert not ledger.exists();ledger.write_text(json.dumps(manifest,indent=2)+'\n')
for v in files:
 p=guarded(P/v['private_path']);s=p.lstat();assert s.st_dev==v['device'] and s.st_ino==v['inode'] and s.st_nlink==1
 assert sha(read(p))==v['sha256'] and stat.S_IMODE(s.st_mode)==v['mode'];p.unlink()
for v in sorted(directories,key=lambda d:len(Path(d['path']).parts),reverse=True):
 p=guarded(P/v['path']);s=p.lstat();assert s.st_dev==v['device'] and s.st_ino==v['inode'];p.rmdir()
assert not root.exists()
p=guarded(E/'ARCHIVE.md');p.write_text(read(p).decode()+'\nCleanup114 reclaims only the closed raw tmp/endpoint-endpoint031-n256-h8 output copy after all422 files and modes match invocation-pilots-001/inputs.tar.xz and its published manifest. All bytes, unique timings and results remain in that unchanged standard archive; source/binary/project summaries remain. cleanup114-manifest.json gives original directory/file modes, archive-member mapping and exact restore instructions. Restore the original root before historical raw-only consumers. No current source, active benchmark, protected parameters or unique failed MIR is touched.\n')
print(json.dumps({'files':len(files),'bytes_reclaimed':manifest['bytes_reclaimed'],'allocated_bytes_reclaimed':manifest['allocated_bytes_reclaimed'],'full_original_bytes_retained':True}))
