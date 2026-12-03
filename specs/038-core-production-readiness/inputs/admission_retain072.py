"""Preserve complete new admission sources, controls and outputs in a standard archive."""
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import sys
import tarfile

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
work = guarded(P / 'admission-retention072002'); work.mkdir(mode=0o700, exist_ok=False)
with guarded(work / 'controller.py').open('xb') as output:
    output.write(read(Path(__file__))); output.flush(); os.fsync(output.fileno())
from phase_profile_logic import require_closed
from source_manifest import verify
from retention_io068 import sync_retained

sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))
require_closed(load(F / 'evidence/admission072-result001/receipt.json'),
               load(F / 'evidence/admission072-result001-source-after.json'), {0})
quality = load(F / 'evidence/current-native-quality-019.json')
native = verify(R, F / 'evidence', quality['files_manifest'])
entries = {}; payloads = {}
def add(name, path):
    assert name not in entries and not Path(name).is_absolute() and '..' not in Path(name).parts
    assert not any(part in {'parameters.bin', 'compression_prover_key.bin', 'core.mir'} for part in Path(name).parts)
    path = guarded(path); info = path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
    raw = read(path); checksum = sha(raw)
    entries[name] = dict(path=name, bytes=len(raw), sha256=checksum, mode=stat.S_IMODE(info.st_mode))
    payloads.setdefault(checksum, raw)
def tree(prefix, root, excluded=frozenset()):
    pending = [guarded(root)]
    while pending:
        directory = pending.pop()
        for item in os.scandir(directory):
            if item.name in {'parameters.bin', 'compression_prover_key.bin', 'core.mir'} | set(excluded):
                continue
            path = guarded(Path(item.path)); info = item.stat(follow_symlinks=False)
            if stat.S_ISDIR(info.st_mode):
                pending.append(path)
            else:
                add(prefix + '/' + str(path.relative_to(root)), path)
for row in native:
    add('native/' + row['path'], R / row['path'])
for item in guarded(F / 'inputs').iterdir():
    if item.name in {'parameters.bin', 'compression_prover_key.bin', 'core.mir'}:
        continue
    if '072' in item.name and item.suffix in ['.py', '.json']:
        add('feature/inputs/' + item.name, item)
for relative in ['checkpoint-072.md', 'contracts/admission-072.md', 'contracts/correspondence.md',
                 'tasks.md', 'readiness.md', 'evidence/admission-feasibility-072.json',
                 'evidence/admission072-controller-frame001.json', 'evidence/admission072-corelimit-frame001.json',
                 'evidence/admission072-resource-baseline001.json']:
    add('feature/' + relative, F / relative)
for item in guarded(F / 'evidence').iterdir():
    if item.name in {'parameters.bin', 'compression_prover_key.bin', 'core.mir'}:
        continue
    if item.name.startswith('admission072-') and item.name != 'admission072-retain002':
        if item.is_dir():
            tree('evidence/' + item.name, item)
        elif item.suffix == '.json':
            name = 'feature/evidence/' + item.name
            if name not in entries: add(name, item)
for name in ['admission072001', 'admission072002', 'admission072003', 'constructor072001', 'admission072baseline001']:
    tree('private/typing-extractions/' + name, P / 'typing-extractions' / name)
for name in ['admission072-controller-frame001', 'admission072-corelimit-frame001',
             'setup-capture072-test-frames001', 'admission-feasibility072-result001']:
    tree('private/' + name, P / name)
tree('private/setup-capture072', P / 'setup-capture072')
tree('private/library-restoration072/library072restore001',
     P / 'library-restoration072/library072restore001', excluded={'imports'})
for relative in ['dispatch071-library002/manifest.json',
                 'test-executable-preservation-admission072cache001/plan.json',
                 'test-executable-preservation-admission072cache001/result.json',
                 'test-executable-preservation-admission072cache001/controller.py']:
    add('private/' + relative, P / relative)
index = dict(format='core038.admission-retention072.v1', entries=[entries[key] for key in sorted(entries)],
             payloads=len(payloads), unchanged_dependency_parent='9c26b6ea2219839edc3630b5c0b0030810b64570',
             compiler_payload='Complete pinned201918398-byte library remains private and is restored using its frozen full manifest; redundant linked compiler payloads are not application evidence.',
             earlier_test_capture_scope=load(P / 'setup-capture072-test-frames001/scope.json'),
             controller_sha256=sha(read(Path(__file__))), whole_product_complete=False)
manifest = guarded(work / 'manifest.json'); manifest.write_text(json.dumps(index, indent=2) + '\n')
archive = guarded(work / 'inputs.tar.xz')
with tarfile.open(archive, 'w:xz', preset=8) as tar:
    for checksum, raw in sorted(payloads.items()):
        member = tarfile.TarInfo('payloads/' + checksum); member.size = len(raw); member.mode = 0o600
        tar.addfile(member, io.BytesIO(raw))
with tarfile.open(archive, 'r:xz') as tar:
    assert tar.getnames() == ['payloads/' + key for key in sorted(payloads)]
    for checksum, wanted in payloads.items():
        member = tar.getmember('payloads/' + checksum)
        assert member.isfile() and member.size == len(wanted)
        with tar.extractfile(member) as stream: raw = stream.read(32 * 1024**2 + 1)
        assert raw == wanted
sync_retained([archive, manifest, work / 'controller.py'], [work, work.parent])
raw = read(archive)
assert os.statvfs(F).f_bavail * os.statvfs(F).f_frsize >= 4009754624 + 2 * len(raw) + 1024**2
public = guarded(F / 'evidence/admission-feasibility-072'); public.mkdir(mode=0o700, exist_ok=False)
for source in [archive, manifest]:
    destination = guarded(public / source.name)
    with destination.open('xb') as output:
        output.write(read(source)); output.flush(); os.fsync(output.fileno())
result = dict(paths=len(entries), payloads=len(payloads), archive_bytes=len(raw), archive_sha256=sha(raw),
              complete_raw_outputs_preserved=True, whole_product_complete=False)
guarded(public / 'index.json').write_text(json.dumps(result, indent=2) + '\n')
sync_retained([public / name for name in ['inputs.tar.xz', 'manifest.json', 'index.json']], [public, public.parent])
print(json.dumps(result))
