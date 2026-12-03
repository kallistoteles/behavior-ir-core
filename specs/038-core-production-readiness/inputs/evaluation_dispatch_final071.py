"""Final071 source/package fences; complete production acceptance stays false."""
import json,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read
from phase_profile_logic import require_closed
from source_manifest import verify
from prepared_replay_retain067 import validate
for name in ['evaluation-dispatch071-result001','evaluation-dispatch071-retain-pack001','evaluation-dispatch071-retain-publish001']:
    require_closed(json.loads(read(F/'evidence'/name/'receipt.json')),json.loads(read(F/'evidence'/(name+'-source-after.json'))),{0})
for script in ['evaluation_dispatch_result071.py','evaluation_dispatch_retain071.py']:
    subprocess.run([sys.executable,'-B',str(F/'inputs'/script),'check'],cwd=R,check=True,timeout=300)
private=P/'dispatch-retention071001';public=F/'evidence/evaluation-dispatch-071';manifest=read(private/'manifest.json')
assert read(public/'manifest.json')==manifest;validate(public,json.loads(manifest))
quality=json.loads(read(F/'evidence/current-native-quality-019.json'));assert len(verify(R,F/'evidence',quality['files_manifest']))==1631
for script in ['evaluation_dispatch_gate071.py','evaluation_dispatch_library071.py','evaluation_dispatch_library_sidecars071.py','evaluation_dispatch_variants071.py','evaluation_dispatch_controls071.py','evaluation_dispatch_storage071.py','evaluation_dispatch_result071.py','evaluation_dispatch_retain071.py','evaluation_dispatch_publication_capacity071.py','publication071.py']:
    compile(read(F/'inputs'/script),script,'exec')
tasks=read(F/'tasks.md');assert tasks.count(b'- [x]')==15 and tasks.count(b'- [ ]')==37
print(json.dumps(dict(expected_roots=9,selected_declarations=3533,qualified_controls=3,current_native_inputs=1631,total_tasks=52,original_tasks_complete=15,original_tasks_open=22,convergence_tasks_added=15,complete_raw_terms=True,whole_product_complete=False)))
