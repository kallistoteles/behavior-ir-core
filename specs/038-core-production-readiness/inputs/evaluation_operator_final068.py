"""Final current-source check for the068 increment, not a production release gate."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from evaluation_operator_result068 import derive
from prepared_replay_retain067 import validate
from endpoint_baseline import executable_digest
from retention_io068 import sync_retained

result = derive()
assert json.loads(read(F / 'evidence/evaluation-operators-068.json')) == result
private = P / 'evaluation-operator-retention068002'
public = F / 'evidence/evaluation-operators-pilot-068'
manifestRaw = read(private / 'manifest.json')
assert manifestRaw == read(public / 'manifest.json')
manifest = json.loads(manifestRaw)
for root in [private, public]:
    validate(root, manifest)
restore = json.loads(read(P / 'evaluation-baseline-capacity068001/restore.json'))
assert restore['mode'] == 'restore' and executable_digest(P / 'endpoint-projects/endpoint065owner/endpoint.exe') == restore['file_sha256']
libraries = P / 'cache-library-preservation-operator068001'
plan = json.loads(read(libraries / 'plan.json'))
for row in plan['rows']:
    raw = read(Path(row['gzip_path']))
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
        decoded = stream.read(32 * 1024**2 + 1)
    assert (len(decoded), hashlib.sha256(decoded).hexdigest()) == (row['bytes'], row['sha256'])
sync_retained([libraries / 'plan.json', *[row['gzip_path'] for row in plan['rows']]], [libraries, libraries.parent])
child = subprocess.run([sys.executable, '-B', str(F / 'inputs/prepared_replay_quality067.py'), 'check'],
    cwd=R, capture_output=True, timeout=180)
print(child.stdout.decode(), end=''); print(child.stderr.decode(), end='', file=sys.stderr)
assert child.returncode == 0
print(json.dumps(dict(expected_roots=30, semantic_controls=5, audit_controls=2,
    both_complete_archives_verified=True, baseline_executable_restored=True,
    native_quality019_revalidated=True, native_inputs=1631,
    t007_complete=False, whole_product_complete=False)))
