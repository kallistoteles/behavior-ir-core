"""Final069 model/package/Native revalidation; no whole-product acceptance."""
import json,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read,guarded
from phase_profile_logic import require_closed
from prepared_replay_retain067 import validate
from source_manifest import verify
for name in ['normalization-result069001','normalization-retain-pack069001','normalization-retain-publish069001']:
 require_closed(json.loads(read(F/'evidence'/name/'receipt.json')),json.loads(read(F/'evidence'/(name+'-source-after.json'))),{0})
for script in ['normalization_result069.py','normalization_retain069.py']:
 subprocess.run([sys.executable,'-B',str(F/'inputs'/script),'check'],cwd=R,check=True,timeout=300)
private=P/'normalization-retention069001';public=F/'evidence/normalization-consequences-069'
manifest=read(private/'manifest.json');assert read(public/'manifest.json')==manifest
validate(public,json.loads(manifest))
quality=json.loads(read(F/'evidence/current-native-quality-019.json'))
assert len(verify(R,F/'evidence',quality['files_manifest']))==1631
for name in ['normalization_contract069.py','normalization_gate069.py','normalization_development069.py','normalization_storage069.py','normalization_controls069.py','normalization_result069.py','normalization_retain069.py','normalization_capacity069.py','normalization_test_capacity069.py','normalization_failed_exports069.py','normalization_relocate069.py','normalization_relocate_compiled069.py','publication_capacity069.py','publication069.py']:
 compile(read(F/'inputs'/name),name,'exec')
tasks=read(F/'tasks.md').decode();assert tasks.count('- [x]')==15 and tasks.count('- [ ]')==22
print(json.dumps(dict(expected_roots=11,qualified_controls=5,private_public_package_verified=True,current_native_inputs=1631,tasks_complete=15,tasks_open=22,whole_product_complete=False)))
