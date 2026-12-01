"""Losslessly retain closed historical receipt and failed native input inventories."""
import gzip,hashlib,json,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039/cleanup111')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
sha=lambda b:hashlib.sha256(b).hexdigest()
def closed(run):
 r=json.loads(read(guarded(E/run/'receipt.json')));a=json.loads(read(guarded(E/(run+'-source-after.json'))))
 assert r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and a['source_unchanged']
 return r,a
paths=[]
qualifications=[]
for child in sorted(guarded(E).iterdir()):
 if child.name in ['parameters.bin','compression_prover_key.bin']:continue
 if not child.name.startswith(('documents-','session-documents-','invocation-','candidate-','migration-parent-')):continue
 if 'prepare' not in child.name and 'scoped' not in child.name:continue
 child=guarded(child)
 if not child.is_dir():continue
 receipt=guarded(child/'receipt.json')
 if not receipt.is_file() or receipt.stat().st_size<8192:continue
 try:r,a=closed(child.name)
 except (AssertionError,FileNotFoundError):continue
 paths.append(receipt)
 qualifications.append({'run':child.name,'source_after_sha256':sha(read(guarded(E/(child.name+'-source-after.json'))))})
# Only these explicitly older canonical runs; keep proof anchors and current029 raw.
for suffix in ['010','011','013','014','015','016']:
 run='canonical-'+suffix
 receipt=guarded(E/run/'receipt.json')
 if not receipt.is_file():continue
 try:r,a=closed(run)
 except (AssertionError,FileNotFoundError):continue
 paths.append(receipt)
 qualifications.append({'run':run,'source_after_sha256':sha(read(guarded(E/(run+'-source-after.json'))))})
guarded(P).mkdir(mode=0o700,exist_ok=False)
rows=[]
for p in dict.fromkeys(paths):
 p=guarded(p);b=read(p);mode=stat.S_IMODE(p.stat().st_mode);target=guarded(p.with_name(p.name+'.gz'))
 assert not target.exists()
 packed=gzip.compress(b,mtime=0);assert gzip.decompress(packed)==b
 backup=guarded(P/p.relative_to(F));backup.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 backup.write_bytes(b);backup.chmod(mode);assert read(backup)==b
 target.write_bytes(packed);target.chmod(mode)
 assert gzip.decompress(read(target))==b and read(p)==b
 rows.append({'path':str(p.relative_to(F)),'gzip_path':str(target.relative_to(F)),
 'bytes':len(b),'sha256':sha(b),'gzip_bytes':len(packed),'gzip_sha256':sha(packed),
 'mode':mode,'backup':str(backup)})
 p.unlink()
result={'qualifications':qualifications,'format':'core038.closed-artifact-gzip.v1','rows':rows,'controller_sha256':sha(read(guarded(Path(__file__)))),
 'bytes_reclaimed':sum(r['bytes']-r['gzip_bytes'] for r in rows),
 'scope':'Only qualified closed historical qualified closed historical native receipts. Every original byte, mode and result remains preserved; exact raw backups retained privately. Current native inventory and raw proof/canonical anchors unchanged. Restore original path/bytes/mode before old consumers requiring raw files. No protected artifacts accessed.'}
guarded(E/'cleanup111-manifest.json').write_text(json.dumps(result,indent=2)+'\n')
p=guarded(E/'ARCHIVE.md');p.write_bytes(read(p)+b'\nCleanup111 losslessly archives the closed qualified closed historical native receipts listed in cleanup111-manifest.json. Exact bytes/modes/statuses and private raw backups are retained. Decode or restore exact original paths and modes before historical readers requiring raw files. Current native inventory and protected anchors remain raw.\n')
print(json.dumps({'files':len(rows),'bytes_reclaimed':result['bytes_reclaimed']}))
