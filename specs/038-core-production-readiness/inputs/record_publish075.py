"""Publish the frozen complete package, including its parent-directory durability barrier."""
import hashlib,json,os,resource,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';E=F/'evidence';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded,allocation_check
from phase_profile_logic import require_closed
from retention_io068 import sync_retained
import record_retain075 as package
from run import select_allocation
assert not guarded(P/'active-tree.json').exists()
allocation_check(select_allocation(F,'phase49'))
resource.setrlimit(resource.RLIMIT_CPU,(240,240));resource.setrlimit(resource.RLIMIT_AS,(8*1024**3,8*1024**3));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
require_closed(json.loads(read(E/'record075-retain001/receipt.json')),json.loads(read(E/'record075-retain001-source-after.json')),{0})
stage=guarded(P/'record-publication075001');stage.mkdir(mode=0o700,exist_ok=False)
(stage/'controller.py').write_bytes(read(Path(__file__)))
sys.argv=[str(F/'inputs/record_retain075.py'),'publish'];package.main()
target=guarded(E/'complete-original-endpoint-075')
files=[target/'inputs.tar.xz',target/'manifest.json.gz',target/'index.json',E/'complete-original-endpoint-075.json']
sync_retained(files,[target,E])
sha=lambda b:hashlib.sha256(b).hexdigest()
result=dict(format='core038.complete-record-publication-barriers075.v1',files=[dict(path=str(p.relative_to(F)),bytes=len(read(p)),sha256=sha(read(p))) for p in files],
 synced_directories=[str(target),str(E)],all_public_payloads_and_directory_entries_synced=True,
 controller_sha256=sha(read(Path(__file__))),scope='Publication of research evidence under the declared local filesystem premises. Full original private raw data remain. This is not a product deployment, whole Core proof or release acceptance.',whole_product_complete=False)
out=E/'record-publication-barriers-075.json';out.write_text(json.dumps(result,indent=2)+'\n')
sync_retained([out,stage/'controller.py'],[E,stage,stage.parent])
print(json.dumps(dict(parent_directory_barrier_performed=True,whole_product_complete=False)))
