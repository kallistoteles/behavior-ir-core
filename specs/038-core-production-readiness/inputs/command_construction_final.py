"""Check the complete command increment, archive restoration and current native QA."""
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
from phase_profile_logic import require_closed


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


for run in ['command-construction-result001', 'command-construction-pack002', 'command-construction-publish001']:
    require_closed(json.loads(read(F / 'evidence' / run / 'receipt.json')),
                   json.loads(read(F / 'evidence' / (run + '-source-after.json'))), {0})
for name in ['entity-construction-pilot-001', 'registry-construction-pilot-001',
             'evaluation-typing-pilot-001', 'expression-model-pilot-001',
             'operation-typing-pilot-001', 'command-scalar-pilot-001']:
    package = guarded(F / 'evidence' / name)
    reference = json.loads(read(package / 'archive-reference.json'))
    assert reference['published_commit'] == 'ace1977264f82adda0ee6f7b135ece7e47d56816'
    destination = guarded(R / reference['restore_destination'])
    assert destination == package / 'inputs.tar.xz' and not destination.exists()
    assert reference['git_path'] == str(destination.relative_to(R))
    assert reference['restore_argv'] == ['git', 'show', reference['published_commit'] + ':' + reference['git_path']]
    mirror = guarded(Path(reference['private_mirror']))
    assert mirror.parent.parent == P and mirror.name == 'inputs.tar.xz'
    raw = read(mirror)
    assert (len(raw), sha(raw)) == (reference['bytes'], reference['sha256'])
    assert subprocess.check_output(reference['restore_argv'], cwd=R) == raw
    blob = subprocess.check_output(['git', 'rev-parse', reference['published_commit'] + ':' + reference['git_path']], cwd=R, text=True).strip()
    assert blob == reference['git_blob']
    with gzip.GzipFile(fileobj=io.BytesIO(read(package / 'manifest.json.gz'))) as stream:
        decoded = stream.read(32 * 1024**2 + 1)
    assert len(decoded) <= 32 * 1024**2
    manifest = json.loads(decoded)
    expected = manifest['archive'] if 'archive' in manifest else dict(bytes=manifest['archive_bytes'], sha256=manifest['archive_sha256'])
    assert (len(raw), sha(raw)) == (expected['bytes'], expected['sha256'])
print(json.dumps(dict(published_archive_references=6, complete_git_and_private_mirrors_verified=True)), flush=True)
for script, mode in [('command_construction_result.py', 'check'),
                     ('command_construction_retain.py', 'check'),
                     ('value_normalization_quality.py', 'check')]:
    child = subprocess.run([sys.executable, '-B', str(F / 'inputs' / script), mode],
                           cwd=R, capture_output=True, timeout=300)
    print(json.dumps(dict(script=script, exit_code=child.returncode)), flush=True)
    print(child.stdout.decode(), end='', flush=True)
    print(child.stderr.decode(), end='', file=sys.stderr, flush=True)
    assert child.returncode == 0
print(json.dumps(dict(command_construction_increment_checked=True, current_native_quality='017', whole_product_complete=False)))
