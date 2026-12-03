"""Standard complete066/067 evidence archive; no historical source promotion."""
import copy
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tarfile

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded as checked_path
from phase_profile_logic import require_closed
from source_manifest import verify

S = P / 'prepared-replay-retention067001'
sha = lambda raw: hashlib.sha256(raw).hexdigest()


def guarded(path):
    path = Path(path)
    if any(part in {'parameters.bin', 'compression_prover_key.bin', 'core.mir'} for part in path.parts):
        raise ValueError('ProtectedRetentionPath')
    return checked_path(path)


def load(path):
    return json.loads(read(guarded(path)))


def digest(path):
    path = guarded(path)
    size = path.stat().st_size
    assert size <= 512 * 1024**2
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(65536), b''):
            h.update(block)
    return size, h.hexdigest()


def walk(path):
    path = guarded(path)
    info = path.lstat()
    assert not stat.S_ISLNK(info.st_mode)
    if stat.S_ISDIR(info.st_mode):
        for child in sorted(path.iterdir()):
            yield from walk(child)
    else:
        assert stat.S_ISREG(info.st_mode)
        yield path


def validate(stage, manifest):
    archive = guarded(stage / 'inputs.tar.xz')
    assert digest(archive) == (manifest['archive_bytes'], manifest['archive_sha256'])
    members = manifest['members']
    indexed = {row['name']: row for row in members}
    entries = manifest['entries']
    assert entries and len(indexed) == len(members)
    assert set(indexed) == {row['archive_member'] for row in entries}
    assert len({row['path'] for row in entries}) == len(entries)
    for row in entries:
        guarded(row['path'])
        member = indexed[row['archive_member']]
        assert (member['bytes'], member['sha256']) == (row['bytes'], row['sha256'])
        assert type(row['mode']) is int and 0 <= row['mode'] <= 0o7777
    with tarfile.open(archive, 'r:xz') as tar:
        assert tar.getnames() == [row['name'] for row in members]
        for row in members:
            assert row['name'] == 'blobs/' + row['sha256']
            item = tar.getmember(row['name'])
            assert item.isfile() and item.size == row['bytes']
            with tar.extractfile(item) as stream:
                h = hashlib.sha256()
                size = 0
                for block in iter(lambda: stream.read(65536), b''):
                    h.update(block)
                    size += len(block)
            assert (size, h.hexdigest()) == (row['bytes'], row['sha256'])


def collect():
    prefix = str(F.relative_to(R))
    raw = subprocess.check_output(['git', 'ls-tree', '-r', '-z', '--full-tree', 'HEAD', '--', prefix], cwd=R)
    baseline = {}
    for record in raw.split(b'\0'):
        if record:
            header, name = record.split(b'\t', 1)
            mode, kind, blob = header.decode().split()
            assert kind == 'blob'
            baseline[name.decode()] = (mode, blob)
    active = guarded(load(P / 'active-tree.json')['output'])
    assert active.parent == E
    paths = set()
    for path in walk(F):
        if path.is_relative_to(active) or (path.parent == E and path.name.startswith(active.name)):
            continue
        data = read(path)
        blob = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
        mode = '100755' if path.stat().st_mode & 0o111 else '100644'
        if baseline.get(str(path.relative_to(R))) != (mode, blob):
            paths.add(path)
    roots = ['commit-cost066-feedback001', 'commit-cost066-probe001', 'commit-cost066-trace001',
        'prepared-replay067-source001', 'allocation-phase40-source001', 'allocation-phase40-small-red001',
        'allocation-phase41-source001', 'endpoint-projects/endpoint065owner',
        'endpoint-projects/endpoint067prepared', 'prepared-replay-endpoint067001',
        'tmp/commit-cost066-baseline1', 'tmp/commit-cost066-baseline2', 'tmp/commit-cost066-small',
        'tmp/commit-cost066-probe001', 'tmp/commit-cost066-trace001',
        'tmp/prepared-replay067-candidate-n256-h8']
    for root in roots:
        paths.update(walk(P / root))
    for relative in ['crates/behavior-core/src/invocation.rs', 'crates/behavior-core/src/invocation/replay.rs']:
        paths.add(guarded(R / relative))
    closures = []
    codes = {'commit-cost-feedback001': {1}, 'allocation-phase41-red001': {1},
        'prepared-replay-work-red001': {101}, 'prepared-replay-retain-red001': {1}}
    for path in sorted(paths):
        if path.name != 'receipt.json' or path.parent.parent != E:
            continue
        run = path.parent.name
        receipt, after = load(path), load(E / (run + '-source-after.json'))
        if run == 'canonical-045':
            assert receipt['exit_code'] == -9 and receipt['stop_reason'] == 'WallLimit'
            assert receipt['tree_empty'] and receipt['group_empty'] and after['source_unchanged']
        else:
            require_closed(receipt, after, codes.get(run, {0}))
        subject_path = E / (run + '-subject.json')
        raw_subject = read(subject_path)
        ref = receipt['source_subject_ref']
        assert (len(raw_subject), sha(raw_subject)) == (ref['bytes'], ref['sha256'])
        subject = json.loads(raw_subject)
        reference = subject['files_manifest']
        assert re.fullmatch('source-inputs-[0-9a-f]{64}\\.json', reference['path'])
        source_path = guarded(E / reference['path'])
        assert digest(source_path) == (reference['bytes'], reference['sha256'])
        paths.add(source_path)
        closures.append(dict(run=run, exit_code=receipt['exit_code'], stop_reason=receipt['stop_reason'],
            receipt_sha256=sha(read(path)), source_after_sha256=sha(read(E / (run + '-source-after.json')))))
    required = {'canonical-045', 'canonical-046', 'commit-cost-feedback001', 'commit-cost-sync-trace001',
        'prepared-replay-work-red001', 'prepared-replay-work-green001', 'prepared-replay-evidence001',
        'prepared-replay-quality-write001', 'prepared-replay-endpoint-build001',
        'prepared-replay-baseline-run001', 'prepared-replay-baseline-restart001',
        'prepared-replay-baseline-preserve001', 'prepared-replay-candidate-run001',
        'prepared-replay-candidate-restart001', 'prepared-replay-endpoint-compare001',
        'prepared-replay-retain-red001', 'prepared-replay-retain-green001'}
    assert required <= {row['run'] for row in closures}
    return sorted(paths), closures


def main():
    mode = sys.argv[1]
    assert mode in ['pack', 'check', 'publish']
    quality = load(E / 'current-native-quality-019.json')
    verify(R, E, quality['files_manifest'])
    if mode == 'pack':
        guarded(S).mkdir(mode=0o700, exist_ok=False)
        paths, closures = collect()
        entries, unique, directories = [], {}, {}
        for path in paths:
            info = guarded(path).stat()
            raw = read(path)
            checksum = sha(raw)
            member = 'blobs/' + checksum
            unique.setdefault(member, raw)
            entries.append(dict(path=str(path), bytes=len(raw), sha256=checksum, archive_member=member,
                mode=stat.S_IMODE(info.st_mode), uid=info.st_uid, gid=info.st_gid,
                mtime_ns=info.st_mtime_ns, atime_ns=info.st_atime_ns))
            parent = path.parent
            while parent != parent.parent and (parent.is_relative_to(F) or parent.is_relative_to(P)):
                if str(parent) not in directories:
                    data = guarded(parent).stat()
                    directories[str(parent)] = dict(path=str(parent), mode=stat.S_IMODE(data.st_mode), uid=data.st_uid, gid=data.st_gid)
                parent = parent.parent
        members = []
        with tarfile.open(guarded(S / 'inputs.tar.xz'), 'w:xz') as tar:
            for name, raw in sorted(unique.items()):
                info = tarfile.TarInfo(name)
                info.size, info.mode, info.mtime = len(raw), 0o600, 0
                tar.addfile(info, io.BytesIO(raw))
                members.append(dict(name=name, bytes=len(raw), sha256=sha(raw)))
        size, checksum = digest(S / 'inputs.tar.xz')
        manifest = dict(format='core038.prepared-replay-retention.v1', entries=entries, members=members,
            directories=list(directories.values()), archive_bytes=size, archive_sha256=checksum,
            closures=closures, native_quality='evidence/current-native-quality-019.json',
            external_base_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=R, text=True).strip(),
            scope='Complete066 diagnosis and067 native source/control/output evidence, including failed runs and three frozen binaries. Unchanged Native/dependency sources remain reachable in the exact external Git parent. No proof export or historical cleanup plan is truncated; prior065 full package remains a separate published dependency. Compiled library/import caches are excluded.',
            restoration='Read the manifest first. Recreate original directories/modes in a staging root or the explicitly indexed owned roots. Restore each complete standard tar member to every indexed path with exact bytes/SHA/mode/owner/timestamps; verify all identities before historical raw-only consumers. Nested baseline archive retains every422 original file/directory for its separately indexed root. Never restore over protected or unrelated paths.',
            whole_product_complete=False)
        guarded(S / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    manifest = load(S / 'manifest.json')
    validate(S, manifest)
    if mode == 'publish':
        run = 'prepared-replay-retain-pack001'
        require_closed(load(E / run / 'receipt.json'), load(E / (run + '-source-after.json')), {0})
        target = guarded(E / 'prepared-replay-pilot-067')
        target.mkdir(mode=0o700, exist_ok=False)
        for name in ['inputs.tar.xz', 'manifest.json']:
            with guarded(target / name).open('xb') as stream:
                stream.write(read(S / name)); stream.flush(); os.fsync(stream.fileno())
        validate(target, manifest)
    print(json.dumps(dict(mode=mode, entries=len(manifest['entries']), members=len(manifest['members']),
        archive_bytes=manifest['archive_bytes'], archive_sha256=manifest['archive_sha256'], whole_product_complete=False)))


if __name__ == '__main__':
    main()
