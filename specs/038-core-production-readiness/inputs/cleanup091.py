"""Losslessly compact the closed recovery archive's large JSON manifest only."""
import gzip,hashlib,json,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence'
P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import guarded,read
from invocation_hash_endpoint_compare import strict_closed
strict_closed('invocation-pilots-retain001');strict_closed('invocation-pilots-publish001')
source=guarded(E/'invocation-pilots-001/manifest.json');target=guarded(source.with_suffix('.json.gz'))
raw=read(source);mode=stat.S_IMODE(source.stat().st_mode)
backup=guarded(P/'invocation-pilots-retention001/manifest.json')
assert read(backup)==raw and not target.exists()
packed=gzip.compress(raw,mtime=0);assert gzip.decompress(packed)==raw
target.write_bytes(packed);target.chmod(mode)
assert gzip.decompress(read(target))==raw and stat.S_IMODE(target.stat().st_mode)==mode
receipt={'format':'core038.lossless-manifest-compaction.v1','path':str(source.relative_to(F)),
 'gzip_path':str(target.relative_to(F)),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
 'gzip_bytes':len(packed),'gzip_sha256':hashlib.sha256(packed).hexdigest(),'mode':mode,
 'private_exact_backup':str(backup),'restoration':'Decode standard gzip, verify original byte count/SHA256, restore the original path and mode before using the original retention controller. Archive member bytes are unchanged.'}
source.unlink()
guarded(E/'cleanup091-manifest.json').write_text(json.dumps(receipt,indent=2)+'\n')
ledger=guarded(E/'ARCHIVE.md');ledger.write_text(read(ledger).decode()+'\nRecovery pilot manifest compaction091: invocation-pilots-001/manifest.json is retained as standard manifest.json.gz, with exact original identity/mode in cleanup091-manifest.json and a private exact backup. Restore the original raw path/mode before using the original retention controller; inputs.tar.xz and its complete member inventory are unchanged.\n')
print(json.dumps({'lossless':True,'bytes_reclaimed':len(raw)-len(packed),'archive_unchanged':True}))
