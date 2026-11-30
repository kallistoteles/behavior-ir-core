"""Bounded real-file gzip controls followed by complete current source/catalog checks."""
import gzip,json,sys,tempfile,subprocess
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/"specs/038-core-production-readiness";P=Path("/var/tmp/behavior-ir-core036-v2/w039")
sys.path[:0]=[str(R/"experiments/kernel037"),str(F/"inputs")]
from runner import read,guarded
from coverage_inventory import read_catalog
with tempfile.TemporaryDirectory(prefix="coverage-gzip-control-",dir=guarded(P/"tmp")) as name:
    root=guarded(Path(name));p=guarded(root/"catalog.json.gz");raw=b'{"exact":[0,1,"value"]}'
    p.write_bytes(gzip.compress(raw,mtime=0))
    assert read_catalog(p)==json.loads(raw)
    p.write_bytes(gzip.compress(b" "*129,mtime=0))
    try:read_catalog(p,max_bytes=128)
    except ValueError as error:assert str(error)=="CoverageCatalogDecodeBound"
    else:raise AssertionError("OversizeCoverageGzipEscaped")
    good=gzip.compress(raw,mtime=0)
    for changed in [good[:-1],good[:-8]+bytes([good[-8]^1])+good[-7:]]:
        p.write_bytes(changed)
        try:read_catalog(p)
        except (EOFError,gzip.BadGzipFile):pass
        else:raise AssertionError("CorruptCoverageGzipEscaped")
for mode in ["check","controls"]:
    subprocess.run([sys.executable,"-B",str(F/"inputs/coverage_inventory.py"),mode],check=True)
print(json.dumps({"exact_roundtrip":True,"oversize_rejected":True,"truncation_rejected":True,"crc_corruption_rejected":True,"current_source_inventory_and_semantic_controls":True}))
