"""Check evaluation input preservation, archive restoration and current native QA."""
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


for run in ['query-evaluation-result001', 'query-evaluation-pack001', 'query-evaluation-publish001']:
    require_closed(json.loads(read(F / 'evidence' / run / 'receipt.json')),
                   json.loads(read(F / 'evidence' / (run + '-source-after.json'))), {0})
for name in ['command-construction-pilot-001', 'type-resolution-pilot-001', 'declaration-validation-pilot-003', 'typing-support-001', 'admitted-schema-pilot-001', 'declared-expression-pilot-001', 'evaluation-input-pilot-001', 'recovery-pilots-001', 'invocation-pilots-001']:
    package = guarded(F / 'evidence' / name)
    reference = json.loads(read(package / 'archive-reference.json'))
    assert reference['published_commit'] == ('e2a6859573c4795790b76247180767f373eabc93' if name in ['recovery-pilots-001', 'invocation-pilots-001'] else '0ea4815c485a2d43bbaa5b74cd27b1dae1950718' if name == 'command-construction-pilot-001' else '9aabb76f89d442f49ecc93269aa421e5f2f8f26c' if name == 'admitted-schema-pilot-001' else '7a00474a8a8a28afb96fcdf06c3ad7410e58131e' if name == 'declared-expression-pilot-001' else 'd7260004f8b647cd33bf5f6fac2bb3f9330905cd' if name == 'evaluation-input-pilot-001' else 'b130c034d6ba4c4a1f5accef27f21fd7bb925799')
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
print(json.dumps(dict(published_archive_references=9, complete_git_and_private_mirrors_verified=True)), flush=True)
for script, mode in [('query_evaluation_result.py', 'check'),
                     ('query_evaluation_retain.py', 'check'),
                     ('value_normalization_quality.py', 'check')]:
    child = subprocess.run([sys.executable, '-B', str(F / 'inputs' / script), mode],
                           cwd=R, capture_output=True, timeout=300)
    print(json.dumps(dict(script=script, exit_code=child.returncode)), flush=True)
    print(child.stdout.decode(), end='', flush=True)
    print(child.stderr.decode(), end='', file=sys.stderr, flush=True)
    assert child.returncode == 0
print(json.dumps(dict(query_evaluation_increment_checked=True, current_native_quality='017', whole_product_complete=False)))
