"""Check the complete registry increment and current native quality together."""
import json
from pathlib import Path
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read
from phase_profile_logic import require_closed

for run in ['registry-construction-result001', 'registry-construction-retain001']:
    require_closed(json.loads(read(F / 'evidence' / run / 'receipt.json')),
                   json.loads(read(F / 'evidence' / (run + '-source-after.json'))), {0})
for script, mode in [('registry_construction_result.py', 'check'),
                     ('registry_construction_retain.py', 'check'),
                     ('value_normalization_quality.py', 'check')]:
    child = subprocess.run([sys.executable, '-B', str(F / 'inputs' / script), mode],
                           cwd=R, capture_output=True, timeout=300)
    print(json.dumps(dict(script=script, exit_code=child.returncode)), flush=True)
    print(child.stdout.decode(), end='', flush=True)
    print(child.stderr.decode(), end='', file=sys.stderr, flush=True)
    assert child.returncode == 0
print(json.dumps(dict(registry_increment_checked=True, current_native_quality='017', whole_product_complete=False)))
