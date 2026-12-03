"""Complete Lean compiler-library context with required sidecars; no application authority."""
import hashlib,json,os,stat,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from retention_io068 import sync_retained
library=guarded(Path(json.loads(read(F/'inputs/tools.json'))['backend'])/'.lake/build/lib/lean')
stage=guarded(P/'dispatch071-library002');stage.mkdir(mode=0o700,exist_ok=False);target=guarded(stage/'imports');target.mkdir()
rows=[];files=[];directories={target,stage};sha=lambda raw:hashlib.sha256(raw).hexdigest()
def visit(root):
    for name in sorted(os.listdir(guarded(root))):
        if name in ['parameters.bin','compression_prover_key.bin','core.mir']:continue
        source=guarded(root/name);info=source.lstat()
        if stat.S_ISDIR(info.st_mode):visit(source);continue
        assert stat.S_ISREG(info.st_mode);raw=read(source);relative=str(source.relative_to(library));copy=guarded(target/relative)
        copy.parent.mkdir(parents=True,exist_ok=True)
        first=guarded(P/'dispatch071-library001/imports'/relative)
        if name.endswith('.olean'):
            assert read(first)==raw;os.link(first,copy)
        else:copy.write_bytes(raw);copy.chmod(0o644)
        assert read(copy)==raw and copy.stat().st_ino!=info.st_ino
        rows.append(dict(path=relative,bytes=len(raw),sha256=sha(raw)));files.append(copy)
        parent=copy.parent
        while parent.is_relative_to(target):directories.add(parent);parent=parent.parent
        assert len(rows)<=4096 and sum(row['bytes'] for row in rows)<=256*1024**2
visit(library)
assert len(rows)==3600 and sum(row['bytes'] for row in rows)<256*1024**2
guarded(stage/'controller.py').write_bytes(read(Path(__file__)))
manifest=dict(format='core038.dispatch-library071.v1',source=str(library),imports=str(target),entries=rows,bytes=sum(row['bytes'] for row in rows),scope='The complete measured compiled library, including mandatory private/server/interpreter companions, is copied from the read-only pinned Aeneas backend. The45,675,496byte main-module subset is linked from the identical owned001 copy; remaining files are fresh independent byte copies. This trusted compiler-library context grants no inherited application correctness or native heap/compiler correspondence.')
guarded(stage/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');sync_retained(files+[stage/'controller.py',stage/'manifest.json'],directories|{stage.parent})
print(json.dumps(dict(modules=len(rows),bytes=manifest['bytes'],application_acceptance=False)))
