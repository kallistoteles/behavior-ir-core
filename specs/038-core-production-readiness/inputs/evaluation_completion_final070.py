"""Final070 package/source fences; whole production acceptance stays false."""
import json,subprocess,sys
from pathlib import Path
R=Path(__file__).absolute().parents[3];F=R/'specs/038-core-production-readiness';P=Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0]=[str(R/'experiments/kernel037'),str(F/'inputs')]
from runner import read
from phase_profile_logic import require_closed
from prepared_replay_retain067 import validate
from source_manifest import verify
for name in ['evaluation-completion070-result001','evaluation-completion070-retain-pack001','evaluation-completion070-retain-publish001']:
    require_closed(json.loads(read(F/'evidence'/name/'receipt.json')),json.loads(read(F/'evidence'/(name+'-source-after.json'))),{0})
for script in ['evaluation_completion_result070.py','evaluation_completion_retain070.py']:
    subprocess.run([sys.executable,'-B',str(F/'inputs'/script),'check'],cwd=R,check=True,timeout=300)
private=P/'completion-retention070001';public=F/'evidence/evaluation-completion-070'
manifest=read(private/'manifest.json');assert read(public/'manifest.json')==manifest;validate(public,json.loads(manifest))
quality=json.loads(read(F/'evidence/current-native-quality-019.json'));assert len(verify(R,F/'evidence',quality['files_manifest']))==1631
for script in ['evaluation_completion_contract070.py','evaluation_completion_gate070.py','evaluation_completion_development070.py','evaluation_completion_capacity070.py','evaluation_completion_cache070.py','evaluation_completion_storage070.py','evaluation_completion_controls070.py','evaluation_completion_result070.py','evaluation_completion_retain070.py','evaluation_completion_publication_capacity070.py','publication070.py']:
    compile(read(F/'inputs'/script),script,'exec')
tasks=read(F/'tasks.md').decode();assert tasks.count('- [x]')==15 and tasks.count('- [ ]')==22
print(json.dumps(dict(expected_roots=57,selected_declarations=5529,qualified_controls=4,complete_raw_terms=True,current_native_inputs=1631,tasks_complete=15,tasks_open=22,whole_product_complete=False)))
