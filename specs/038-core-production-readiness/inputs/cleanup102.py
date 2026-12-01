"""Losslessly retain closed historical receipt and failed native input inventories."""
import gzip,hashlib,json,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039/cleanup102')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
sha=lambda b:hashlib.sha256(b).hexdigest()
def closed(run):
 r=json.loads(read(guarded(E/run/'receipt.json')));a=json.loads(read(guarded(E/(run+'-source-after.json'))))
 assert r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and a['source_unchanged']
 return r,a
closed('canonical-028')
paths=[E/'canonical-028/receipt.json']
r,a=closed('migration-retry-green001');assert r['exit_code']==0
refs=json.loads(read(guarded(E/a['manifest']['path'])))
v=next(v for v in refs if v['path']=='crates/behavior-store/tests/prepared_migration_parent.rs')
assert sha(read(guarded(R/v['path'])))!=v['sha256']
paths.append(E/a['manifest']['path'])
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
result={'format':'core038.closed-artifact-gzip.v1','rows':rows,'controller_sha256':sha(read(guarded(Path(__file__)))),
 'bytes_reclaimed':sum(r['bytes']-r['gzip_bytes'] for r in rows),
 'scope':'Only qualified closed historical closed historical receipt and superseded green native input inventory. Every original byte, mode and result remains preserved; exact raw backups retained privately. Current native inventory and raw proof/canonical anchors unchanged. Restore original path/bytes/mode before old consumers requiring raw files. No protected artifacts accessed.'}
guarded(E/'cleanup102-manifest.json').write_text(json.dumps(result,indent=2)+'\n')
p=guarded(E/'ARCHIVE.md');p.write_bytes(read(p)+b'\nCleanup102 losslessly archives the closed closed historical receipt and superseded green native input inventory listed in cleanup102-manifest.json. Exact bytes/modes/statuses and private raw backups are retained. Decode or restore exact original paths and modes before historical readers requiring raw files. Current native inventory and protected anchors remain raw.\n')
print(json.dumps({'files':len(rows),'bytes_reclaimed':result['bytes_reclaimed']}))
