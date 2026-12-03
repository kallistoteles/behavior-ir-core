"""Verify preserved published059 bytes, complete members and unchanged native QA."""
import copy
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
from command_construction_retain import verify

require_closed(json.loads(read(F / 'evidence/admitted-schema-development005/receipt.json')),
               json.loads(read(F / 'evidence/admitted-schema-development005-source-after.json')), {0})
package = F / 'evidence/command-construction-pilot-001'
reference = json.loads(read(package / 'archive-reference.json'))
assert reference['published_commit'] == '0ea4815c485a2d43bbaa5b74cd27b1dae1950718'
destination = guarded(R / reference['restore_destination'])
assert destination == package / 'inputs.tar.xz' and not destination.exists()
assert reference['git_path'] == str(destination.relative_to(R))
assert reference['restore_argv'] == ['git', 'show', reference['published_commit'] + ':' + reference['git_path']]
archive = guarded(Path(reference['private_mirror']))
assert archive.parent.parent == P and archive.name == 'inputs.tar.xz'
raw = read(archive)
assert (len(raw), hashlib.sha256(raw).hexdigest()) == (reference['bytes'], reference['sha256'])
assert subprocess.check_output(reference['restore_argv'], cwd=R) == raw
assert subprocess.check_output(['git', 'rev-parse', reference['published_commit'] + ':' + reference['git_path']], cwd=R, text=True).strip() == reference['git_blob']
with gzip.GzipFile(fileobj=io.BytesIO(read(package / 'manifest.json.gz'))) as stream:
    decoded = stream.read(32 * 1024**2 + 1)
assert len(decoded) <= 32 * 1024**2
manifest = json.loads(decoded)
assert len(manifest['files']) == 1994
assert (len(raw), hashlib.sha256(raw).hexdigest()) == (manifest['archive']['bytes'], manifest['archive']['sha256'])
verify(archive, manifest)
for case in ['omission', 'corruption']:
    changed = copy.deepcopy(manifest)
    if case == 'omission':
        changed['files'].pop()
    else:
        changed['files'][0]['sha256'] = '0' * 64
    try:
        verify(archive, changed)
    except AssertionError:
        pass
    else:
        raise AssertionError('PreservedArchiveControlEscaped:' + case)
child = subprocess.run([sys.executable, '-B', str(F / 'inputs/value_normalization_quality.py'), 'check'],
                       cwd=R, capture_output=True, timeout=300)
print(child.stdout.decode(), end='')
print(child.stderr.decode(), end='', file=sys.stderr)
assert child.returncode == 0
print(json.dumps(dict(preserved_archive_bytes=len(raw), complete_members=1994, git_and_mirror_equal=True,
    omission_rejected=True, corruption_rejected=True, native_quality='017',
    storage_validation_only=True, fresh_proof_acceptance=False, whole_product_complete=False)))
