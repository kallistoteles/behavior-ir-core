"""Complete standard068 sources/proofs/controls package, excluding compiler caches."""
import hashlib
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tarfile

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read
from prepared_replay_retain067 import guarded, validate
from phase_profile_logic import require_closed
from command_construction_result import complete_export
from evaluation_operator_controls068 import CASES
from source_manifest import verify
from retention_io068 import sync_retained

BASE = '216ee6461aa10639e45cb07bb6547855fe33b1f4'
S = P / 'evaluation-operator-retention068002'
PUBLIC = E / 'evaluation-operators-pilot-068'
sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))

def walk(path):
    path = guarded(path)
    info = path.lstat()
    assert not stat.S_ISLNK(info.st_mode)
    if stat.S_ISDIR(info.st_mode):
        for child in sorted(path.iterdir()):
            if child.name in {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'compiled', 'imports'}:
                continue
            yield from walk(child)
    else:
        assert stat.S_ISREG(info.st_mode)
        yield path

def collect():
    git = '/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git'
    raw = subprocess.check_output([git, 'ls-tree', '-r', '-z', '--full-tree', BASE, '--', str(F.relative_to(R))], cwd=R)
    baseline = {}
    for record in raw.split(b'\0'):
        if record:
            header, name = record.split(b'\t', 1)
            mode, kind, blob = header.decode().split()
            assert kind == 'blob'
            baseline[name.decode()] = (mode, blob)
    active = guarded(Path(load(P / 'active-tree.json')['output']))
    assert active.parent == E
    paths = set()
    for path in walk(F):
        if path.is_relative_to(PUBLIC) or path.is_relative_to(active) or (
            path.parent == E and path.name.startswith(active.name)):
            continue
        data = read(path)
        blob = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
        mode = '100755' if path.stat().st_mode & 0o111 else '100644'
        if baseline.get(str(path.relative_to(R))) != (mode, blob):
            paths.add(path)
    roots = ['allocation-phase42-source001', 'evaluation-operator-source068001', 'retention-io068-source001',
        'evaluation-baseline-capacity068-preflight001', 'evaluation-baseline-capacity068001',
        'evaluation-capacity068001', 'evaluation-operator-controls068001', 'evaluation-operator-retention068001']
    roots += ['evaluation-operator-development/' + name for name in
        ['operator068red001', *[f'operator068dev{i:03d}' for i in range(2, 20)]]]
    names = ['operator068proof001', 'operator068benign001'] + [
        'operator068' + case.replace('-', '') + '001' for case, _, _ in CASES]
    roots += ['registry-construction-checks/' + name for name in names]
    roots += ['tmp/' + name + '-proof-output' for name in names[:2]]
    for relative in roots:
        paths.update(walk(P / relative))
    # Opaque Git/index backups and compiler binaries are never package inputs.
    # Cache ledgers suffice here; full source/proof/command inputs are included.
    for relative in ['evaluation-compiled-preservation068001/plan.json',
        *['cache-library-preservation-operator068001/' + name for name in
          ['controller.py', 'policy.json', 'plan.json']]]:
        paths.add(guarded(P / relative))
    require_closed(load(E / 'evaluation-operator-result001/receipt.json'),
        load(E / 'evaluation-operator-result001-source-after.json'), {0})
    quality = load(E / 'current-native-quality-019.json')
    verify(R, E, quality['files_manifest'])
    virtual = []
    for name in names[:2]:
        retention = load(P / 'tmp' / (name + '-compiled-retention/plan.json'))
        for row in retention['complete_exports']:
            payload = complete_export(Path(row['path']))
            assert (len(payload), sha(payload)) == (row['bytes'], row['sha256'])
            virtual.append((row, payload))
    return sorted(paths), virtual

def main():
    mode = sys.argv[1]
    assert mode in ['pack', 'check', 'publish']
    if mode == 'pack':
        guarded(S).mkdir(mode=0o700, exist_ok=False)
        paths, virtual = collect()
        unique, entries, directories = {}, [], {}
        def add(path, payload, metadata):
            checksum = sha(payload)
            member = 'blobs/' + checksum
            unique.setdefault(member, payload)
            entries.append(dict(path=str(path), bytes=len(payload), sha256=checksum, archive_member=member,
                **{key: metadata[key] for key in ['mode', 'uid', 'gid', 'atime_ns', 'mtime_ns']}))
            parent = path.parent
            while parent != parent.parent and (parent.is_relative_to(F) or parent.is_relative_to(P)):
                if str(parent) not in directories:
                    info = guarded(parent).stat()
                    directories[str(parent)] = dict(path=str(parent), mode=stat.S_IMODE(info.st_mode), uid=info.st_uid, gid=info.st_gid)
                parent = parent.parent
        for path in paths:
            info = guarded(path).stat()
            add(path, read(path), dict(mode=stat.S_IMODE(info.st_mode), uid=info.st_uid, gid=info.st_gid,
                atime_ns=info.st_atime_ns, mtime_ns=info.st_mtime_ns))
        for row, payload in virtual:
            add(guarded(Path(row['path'])), payload, row)
        members = []
        with tarfile.open(guarded(S / 'inputs.tar.xz'), 'w:xz') as tar:
            for name, payload in sorted(unique.items()):
                item = tarfile.TarInfo(name)
                item.size, item.mode, item.mtime = len(payload), 0o600, 0
                tar.addfile(item, io.BytesIO(payload))
                members.append(dict(name=name, bytes=len(payload), sha256=sha(payload)))
        archive = read(S / 'inputs.tar.xz')
        manifest = dict(format='core038.evaluation-operator-retention068.v1', entries=entries,
            members=members, directories=list(directories.values()), archive_bytes=len(archive),
            archive_sha256=sha(archive), external_base_commit=BASE,
            scope='Complete068 model/contract/control/source/command/output and failed-run evidence through result001. Both full original and invalid proof exports are indexed as raw paths as well as their actual gzip transports. Unchanged Native/dependency/tool inputs remain in the exact external Git parent. Reproducible compiled caches and opaque private Git/index backups are excluded; their owned restoration ledgers remain explicit.',
            restoration='Inspect this complete standard manifest first. Recreate indexed directories in staging, restore every tar blob to all indexed raw paths with exact SHA/bytes/mode/owner/timestamps, and verify identities before historical raw-only consumers. Full raw proof exports and gzip transports are both retained. Restore unchanged repository dependencies from the exact external base. Rebuild compiler caches from the complete source projects/commands and pinned SDK/compiler; no application proof authority is inherited from caches.',
            whole_product_complete=False)
        guarded(S / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        sync_retained([S / 'manifest.json', S / 'inputs.tar.xz'], [S, S.parent])
    manifest = load(S / 'manifest.json')
    validate(S, manifest)
    if mode == 'publish':
        require_closed(load(E / 'evaluation-operator-retain-pack002/receipt.json'),
            load(E / 'evaluation-operator-retain-pack002-source-after.json'), {0})
        guarded(PUBLIC).mkdir(mode=0o700, exist_ok=False)
        for name in ['manifest.json', 'inputs.tar.xz']:
            with guarded(PUBLIC / name).open('xb') as stream:
                stream.write(read(S / name)); stream.flush(); os.fsync(stream.fileno())
        sync_retained([PUBLIC / 'manifest.json', PUBLIC / 'inputs.tar.xz'], [PUBLIC, PUBLIC.parent])
        validate(PUBLIC, manifest)
    print(json.dumps(dict(mode=mode, entries=len(manifest['entries']), complete_payloads=len(manifest['members']),
        archive_bytes=manifest['archive_bytes'], archive_sha256=manifest['archive_sha256'], whole_product_complete=False)))

if __name__ == '__main__':
    main()
