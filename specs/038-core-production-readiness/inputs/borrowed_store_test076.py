"""Scoped pinned release-profile decoder tests; preserve each compiler/test outcome."""
import json,os,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from endpoint_baseline import environment
label=sys.argv[1];assert label.isalnum()
work=guarded(P/('borrowed-store076-'+label));work.mkdir(mode=0o700,exist_ok=False)
guarded(work/'controller.py').write_bytes(read(Path(__file__)))
cargo=json.loads(read(F/'inputs/tools.json'))['native']['cargo']['path']
test=sys.argv[2] if len(sys.argv)>2 else 'decoded_projection_tests'
argv=[cargo,'test','--release','--offline','--locked','-p','behavior-store','--lib','--features','validation-work',test,'--','--nocapture']
guarded(work/'command.json').write_text(json.dumps(dict(argv=argv,profile='Pinned opt3/overflow-on/assertions-off diagnostic release; default canonical QA remains separately required',prospective_growth=dict(cache_bytes=150*1024**2,temporary_bytes=40*1024**2,evidence_bytes=2*1024**2),whole_product_complete=False),indent=2)+'\n')
r=subprocess.run(argv,cwd=R,env=environment(),capture_output=True,timeout=1600)
for path,raw in [(work/'stdout.txt',r.stdout),(work/'stderr.txt',r.stderr)]:guarded(path).write_bytes(raw)
guarded(work/'result.json').write_text(json.dumps(dict(exit_code=r.returncode,whole_product_complete=False))+'\n')
print(r.stdout.decode()[-10000:],flush=True);print(r.stderr.decode()[-2500:],file=sys.stderr,flush=True)
raise SystemExit(r.returncode)
