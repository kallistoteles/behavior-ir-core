"""Bounded restoration of the complete pinned Lean library, with real controls.

This restores compiler inputs. It establishes no Core theorem or runtime claim.
"""
import hashlib
import json
import os
from pathlib import Path
import resource
import stat
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, GateRunner37

name = sys.argv[1]
assert len(sys.argv) == 2 and name.isalnum()
work = guarded(P / 'library-restoration072' / name)
work.mkdir(parents=True, mode=0o700, exist_ok=False)
with guarded(work / 'controller.py').open('xb') as output:
    output.write(read(Path(__file__))); output.flush(); os.fsync(output.fileno())
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

from run import select_profile, select_allocation
from model_gate import tools
from nonpos_lean_probe_v2 import dependency_library_paths
from retention_io068 import sync_retained

sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))
profile, digest = select_profile(F, 'data-reserve3824')
observer = GateRunner37(profile_path=profile, expected_sha=digest,
                        allocation_path=select_allocation(F, 'phase45'))
before = observer.growth('admission')
manifest_raw = read(P / 'dispatch071-library002/manifest.json')
assert sha(manifest_raw) == load(F / 'inputs/evaluation-dispatch-foundations071.json')['library_manifest_sha256']
manifest = json.loads(manifest_raw)
rows = manifest['entries']
assert len(rows) == 3600 and sum(row['bytes'] for row in rows) == 201918398
assert len(rows) <= 4096 and manifest['bytes'] <= 256 * 1024**2
expected = {}
for row in rows:
    relative = Path(row['path'])
    assert not relative.is_absolute() and '..' not in relative.parts
    assert not any(part in {'parameters.bin', 'compression_prover_key.bin', 'core.mir'} for part in relative.parts)
    assert row['path'] not in expected and 0 <= row['bytes'] <= 32 * 1024**2
    expected[row['path']] = row
owned = guarded(P / 'dispatch071-library002/imports')
pinned = guarded(Path(manifest['source']))
assert str(pinned) == str(Path(load(F / 'inputs/tools.json')['backend']) / '.lake/build/lib/lean')
fallback = []
for row in rows:
    path = guarded(owned / row['path'])
    if not path.exists():
        fallback.append(row)
# Existing owned payloads can be hard linked without a second inode payload.
# Missing payloads are copied from the read-only pinned backend, never linked.
projected_new_payload = sum(row['bytes'] for row in fallback)
assert before['cache'] + projected_new_payload + 2 * 1024**2 <= observer.limits['cache_bytes'], 'LibraryCacheAdmission'
target = guarded(work / 'imports'); target.mkdir()
files = []
directories = {work, work.parent, target}
for row in rows:
    source = guarded(owned / row['path'])
    existing = source.exists()
    if not existing:
        source = guarded(pinned / row['path'])
    info = source.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
    raw = read(source)
    assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
    destination = guarded(target / row['path'])
    destination.parent.mkdir(parents=True, exist_ok=True)
    if existing:
        os.link(source, destination)
    else:
        with destination.open('xb') as output:
            output.write(raw); output.flush(); os.fsync(output.fileno())
    files.append(destination)
    parent = destination.parent
    while parent.is_relative_to(target):
        directories.add(parent); parent = parent.parent

def verify():
    seen = set()
    pending = [target]
    while pending:
        directory = pending.pop()
        for item in os.scandir(directory):
            if item.name in {'parameters.bin', 'compression_prover_key.bin', 'core.mir'}:
                raise ValueError('ProtectedLibraryName')
            path = guarded(Path(item.path)); info = item.stat(follow_symlinks=False)
            if stat.S_ISDIR(info.st_mode):
                pending.append(path); continue
            if not stat.S_ISREG(info.st_mode):
                raise ValueError('LibraryFileKind')
            relative = str(path.relative_to(target))
            if relative not in expected:
                raise ValueError('UnexpectedLibraryFile')
            row = expected[relative]; raw = read(path)
            if (len(raw), sha(raw)) != (row['bytes'], row['sha256']):
                raise ValueError('LibraryFileIdentity')
            seen.add(relative)
    if seen != set(expected):
        raise ValueError('MissingLibraryFile')

verify()
controls = []
companion = guarded(target / 'Aeneas.olean.server')
original = guarded(owned / 'Aeneas.olean.server')
for case, wanted in [('missing-companion', 'MissingLibraryFile'), ('corrupt-companion', 'LibraryFileIdentity')]:
    companion.unlink()
    if case == 'corrupt-companion':
        companion.write_bytes(b'wrong compiler companion\n')
    try:
        verify()
    except ValueError as error:
        assert str(error) == wanted
        controls.append(dict(case=case, rejected=str(error)))
    else:
        raise AssertionError('LibraryControlSurvived')
    if companion.exists():
        assert read(companion) == b'wrong compiler companion\n'; companion.unlink()
    # The canonical owned source is untouched throughout these controls.
    if original.exists():
        os.link(original, companion)
    else:
        companion.write_bytes(read(pinned / 'Aeneas.olean.server'))
extra = guarded(target / 'unexpected.context')
extra.write_bytes(b'unlisted\n')
try:
    verify()
except ValueError as error:
    assert str(error) == 'UnexpectedLibraryFile'
    controls.append(dict(case='unlisted-file', rejected=str(error)))
else:
    raise AssertionError('LibraryControlSurvived')
assert read(extra) == b'unlisted\n'; extra.unlink()
verify()
config = tools()
source = guarded(work / 'Main.lean')
source.write_text('import Aeneas\nexample : True := by trivial\n')
dependencies = dependency_library_paths(Path(load(F / 'inputs/tools.json')['backend']))
env = {**os.environ, **config['environment'],
       'LEAN_PATH': os.pathsep.join(map(str, [target, *dependencies])), 'LEAN_NUM_THREADS': '1'}
env.pop('LD_PRELOAD', None)
argv = [str(Path(config['sdk']) / 'bin/lean'), '-j1', '-M4096', '-o', str(work / 'Main.olean'), str(source)]
child = subprocess.run(argv, cwd=work, env=env, capture_output=True, timeout=120)
for channel, raw in [('stdout', child.stdout), ('stderr', child.stderr)]:
    guarded(work / (channel + '.txt')).write_bytes(raw)
guarded(work / 'command.json').write_text(json.dumps(dict(argv=argv, exit_code=child.returncode)) + '\n')
assert child.returncode == 0, child.stderr.decode()
after = observer.growth('final')
assert after['cache'] <= observer.limits['cache_bytes']
assert after['cache'] - before['cache'] <= projected_new_payload + 2 * 1024**2
result = dict(format='core038.complete-library-restoration072.v1', files=len(rows),
              payload_bytes=manifest['bytes'], manifest_sha256=sha(manifest_raw),
              newly_copied_payload_bytes=projected_new_payload,
              before_exclusive_roles=before, after_exclusive_roles=after,
              controls=controls, fresh_lean_import_exit_code=child.returncode,
              unchanged_dependency_library_paths=[str(path) for path in dependencies],
              controller_sha256=sha(read(Path(__file__))),
              scope='Operational compiler-input restoration only; no Core proof, native correspondence or production acceptance.',
              whole_product_complete=False)
guarded(work / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
sync_retained(files + [work / 'controller.py', work / 'result.json'], directories)
print(json.dumps(result))
