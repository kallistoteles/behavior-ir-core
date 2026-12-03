"""Keep a published historical archive in Git and a verified private mirror."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed

BASE = 'f09cd1018a9d7e7c06f5f8f3587fdc67f2590b94'
OWNER065_ARCHIVES = ['evidence/constructed-history-pilot-001/inputs.tar.xz', 'evidence/publication-check-pilot-001/inputs.tar.xz', 'evidence/transition-model-pilot-001/inputs.tar.xz', 'evidence/read-model-pilot-001/inputs.tar.xz', 'evidence/migration-model-pilot-001/inputs.tar.xz', 'evidence/single-migration-model-pilot-001/inputs.tar.xz', 'evidence/relational-model-pilot-001/inputs.tar.xz', 'evidence/value-normalization-pilot-001/inputs.tar.xz', 'evidence/acceptance-products-pilot-064/inputs.tar.xz']
label = sys.argv[1] if len(sys.argv) > 1 else None
policy = None
if label is not None:
    import re
    assert len(sys.argv) == 2 and re.fullmatch('[a-z0-9-]+', label)
    policy = json.loads(read(F / 'inputs' / ('published-archive-preserve-' + label + '.json')))
    assert set(policy) == {'published_commit', 'archive', 'closed_run'}
    assert policy['archive'] in ['evidence/entity-construction-pilot-001/inputs.tar.xz', 'evidence/registry-construction-pilot-001/inputs.tar.xz',
        'evidence/evaluation-typing-pilot-001/inputs.tar.xz', 'evidence/expression-model-pilot-001/inputs.tar.xz',
        'evidence/operation-typing-pilot-001/inputs.tar.xz', 'evidence/command-scalar-pilot-001/inputs.tar.xz',
        'evidence/command-construction-pilot-001/inputs.tar.xz', 'evidence/declaration-validation-pilot-003/inputs.tar.xz',
        'evidence/type-resolution-pilot-001/inputs.tar.xz', 'evidence/typing-support-001/inputs.tar.xz',
        'evidence/admitted-schema-pilot-001/inputs.tar.xz', 'evidence/declared-expression-pilot-001/inputs.tar.xz', 'evidence/evaluation-input-pilot-001/inputs.tar.xz',
        'evidence/recovery-pilots-001/inputs.tar.xz', 'evidence/invocation-pilots-001/inputs.tar.xz',
        'evidence/query-evaluation-pilot-001/inputs.tar.xz'] + OWNER065_ARCHIVES
    BASE = policy['published_commit']
    assert re.fullmatch('[a-f0-9]{40}', BASE)
closed_run = policy['closed_run'] if policy else 'command-scalar-final-check001'
assert closed_run.replace('-', '').isalnum()
sha = lambda raw: hashlib.sha256(raw).hexdigest()
assert not guarded(P / 'active-tree.json').exists()
require_closed(json.loads(read(F / 'evidence' / closed_run / 'receipt.json')),
               json.loads(read(F / 'evidence' / (closed_run + '-source-after.json'))), {0})
archive = guarded(F / (policy['archive'] if policy else 'evidence/wire-primitive-pilot-001/inputs.tar.xz'))
metadata = archive.lstat()
assert stat.S_ISREG(metadata.st_mode) and metadata.st_uid == os.getuid() and metadata.st_nlink == 1
raw = read(archive)
relative = str(archive.relative_to(R))
published = subprocess.check_output(['git', 'show', BASE + ':' + relative], cwd=R)
assert raw == published
blob = subprocess.check_output(['git', 'rev-parse', BASE + ':' + relative], cwd=R, text=True).strip()
with gzip.GzipFile(fileobj=io.BytesIO(read(archive.parent / 'manifest.json.gz'))) as stream:
    manifest_raw = stream.read(32 * 1024**2 + 1)
assert len(manifest_raw) <= 32 * 1024**2
manifest = json.loads(manifest_raw)
if 'archive' in manifest:
    expected_archive = manifest['archive']
else:
    assert policy and policy['archive'] in ['evidence/expression-model-pilot-001/inputs.tar.xz', 'evidence/operation-typing-pilot-001/inputs.tar.xz', 'evidence/typing-support-001/inputs.tar.xz',
        'evidence/recovery-pilots-001/inputs.tar.xz', 'evidence/invocation-pilots-001/inputs.tar.xz'] + OWNER065_ARCHIVES
    expected_archive = dict(bytes=manifest['archive_bytes'], sha256=manifest['archive_sha256'])
assert (len(raw), sha(raw)) == (expected_archive['bytes'], expected_archive['sha256'])
stage = guarded(P / ('published-archive-preservation-' + label if label else 'published-archive-preservation058001'))
stage.mkdir(mode=0o700, exist_ok=False)
guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
mirror = guarded(stage / 'inputs.tar.xz')
with mirror.open('xb') as stream:
    stream.write(raw)
    stream.flush()
    os.fsync(stream.fileno())
mirror.chmod(0o400)
assert read(mirror) == raw
reference = dict(format='core038.published-archive-reference.v1', published_commit=BASE,
    git_path=relative, git_blob=blob, bytes=len(raw), sha256=sha(raw), private_mirror=str(mirror),
    original_mode=stat.S_IMODE(metadata.st_mode), original_uid=metadata.st_uid, original_gid=metadata.st_gid,
    original_atime_ns=metadata.st_atime_ns, original_mtime_ns=metadata.st_mtime_ns,
    restore_argv=['git', 'show', BASE + ':' + relative], restore_destination=relative,
    restoration='Restore the exact original path from the retained reachable Git blob or complete private mirror; verify bytes/SHA and restore recorded mode/ownership/timestamps before historical raw-only consumers. The archive is unchanged and remains in published Git history. This removes a duplicate worktree body only, not historical evidence.',
    qualification='Published archive equals the exact Git object and its retained standard manifest; full private mirror fsynced and byte-checked before worktree removal. Latest supervised checks are closed. No old proof acceptance is inherited.',
    controller_sha256=sha(read(Path(__file__))), validation_acceptance=False)
encoded = (json.dumps(reference, indent=2) + '\n').encode()
guarded(stage / 'reference.json').write_bytes(encoded)
destination = guarded(archive.parent / 'archive-reference.json')
with destination.open('xb') as stream:
    stream.write(encoded)
    stream.flush()
    os.fsync(stream.fileno())
assert sha(read(archive)) == sha(read(mirror)) == reference['sha256']
assert archive.lstat().st_nlink == 1 and archive.lstat().st_ino == metadata.st_ino
archive.unlink()
for directory in [stage, archive.parent]:
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
assert sha(subprocess.check_output(reference['restore_argv'], cwd=R)) == reference['sha256']
print(json.dumps(dict(bytes_moved_from_duplicate_worktree_body=len(raw), git_blob=blob,
                      full_private_mirror=True, historical_archive_bytes_preserved=True)))
