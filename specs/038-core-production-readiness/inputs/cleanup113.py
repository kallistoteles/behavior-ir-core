"""Lossless retention of two superseded canonical native input inventories."""
import gzip,hashlib,io,json,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039/cleanup113')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
sha=lambda b:hashlib.sha256(b).hexdigest()
def load(p):
 p=guarded(p)
 if not p.exists():p=guarded(p.with_name(p.name+'.gz'))
 raw=read(p)
 if p.suffix=='.gz':
  with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:raw=stream.read(32*1024**2+1)
 if len(raw)>32*1024**2:raise ValueError('InventoryArchiveDecodeBound')
 return raw,json.loads(raw)
_,active=load(E/'canonical-029-source-after.json')
guarded(P).mkdir(mode=0o700,exist_ok=False)
rows=[]
for run in ['canonical-027','canonical-028']:
 rraw,r=load(E/run/'receipt.json');araw,a=load(E/(run+'-source-after.json'))
 assert r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and a['source_unchanged']
 assert a['manifest']['path']!=active['manifest']['path']
 p=guarded(E/a['manifest']['path']);raw=read(p)
 assert len(raw)==a['manifest']['bytes'] and sha(raw)==a['manifest']['sha256']
 mode=stat.S_IMODE(p.stat().st_mode);target=guarded(p.with_name(p.name+'.gz'));assert not target.exists()
 packed=gzip.compress(raw,mtime=0);assert gzip.decompress(packed)==raw
 backup=guarded(P/p.name);backup.write_bytes(raw);backup.chmod(mode);assert read(backup)==raw
 target.write_bytes(packed);target.chmod(mode);assert gzip.decompress(read(target))==raw and read(p)==raw
 rows.append({'run':run,'path':str(p.relative_to(F)),'gzip_path':str(target.relative_to(F)),
 'bytes':len(raw),'sha256':sha(raw),'gzip_bytes':len(packed),'gzip_sha256':sha(packed),
 'mode':mode,'backup':str(backup),'receipt_sha256':sha(rraw),'source_after_sha256':sha(araw)})
 p.unlink()
x={'format':'core038.closed-native-inventory-gzip.v1','rows':rows,
 'controller_sha256':sha(read(guarded(Path(__file__)))),'bytes_reclaimed':sum(v['bytes']-v['gzip_bytes'] for v in rows),
 'scope':'Only two closed superseded canonical native source inventories, exact bytes/modes/statuses and private raw backups retained. Current canonical029 native list and protected raw proof anchors stay raw. Restore original path/bytes/mode before old raw-only consumers; no semantic result changes or protected artifact access.'}
guarded(E/'cleanup113-manifest.json').write_text(json.dumps(x,indent=2)+'\n')
p=guarded(E/'ARCHIVE.md');p.write_bytes(read(p)+b'\nCleanup113 losslessly retains the superseded canonical027/028 native inventories as standard gzip. Exact original bytes/modes, closure/source qualifications and private backups are in cleanup113-manifest.json. Restore exact raw paths/modes before historical raw-only readers. Current canonical029 input inventory and all protected proof anchors remain raw.\n')
print(json.dumps({'files':len(rows),'bytes_reclaimed':x['bytes_reclaimed']}))
