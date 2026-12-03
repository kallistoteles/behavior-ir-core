"""Complete recorded071 actual-source/proof/control package; full raw terms and private variants."""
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
from source_manifest import verify
from retention_io068 import sync_retained

BASE = '39cfbb6312c23517dfc253e5840adea94292e511'
S = P / 'dispatch-retention071001'
PUBLIC = E / 'evaluation-dispatch-071'
sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))

def walk(path):
    path = guarded(path)
    info = path.lstat()
    assert not stat.S_ISLNK(info.st_mode)
    if stat.S_ISDIR(info.st_mode):
        for child in sorted(path.iterdir()):
            if child.name in {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'compiled', 'imports', 'stdout.txt.gz', 'wrong-root-proof.jsonl.gz'}:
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
    positive = ['dispatch071proof001', 'dispatch071benignproof001']
    controls = ['dispatch071mutant001', 'dispatch071weakroot001', 'dispatch071axiomroot001']
    failures = ['dispatch071red001', 'dispatch071red002', 'dispatch071red003', 'dispatch071red004', 'dispatch071dev001', 'dispatch071dev002', 'dispatch071dev003']
    names = positive + controls + failures
    roots = ['allocation-phase45-source001', 'dispatch071-setup-controller-reconstruction001', 'dispatch071-controls001',
        'dispatch071-source-variants/benign001', 'dispatch071-source-variants/mutant001']
    roots += ['typing-extractions/' + name for name in ['dispatch071001', 'dispatch071mut001', 'dispatch071benign001']]
    roots += ['registry-construction-checks/' + name for name in names]
    roots += ['tmp/' + name + '-proof-output' for name in positive]
    for relative in roots:
        paths.update(walk(P / relative))
    for stage in ['dispatch071-library001', 'dispatch071-library002', 'test-executable-preservation-dispatch071cache001']:
        for leaf in ['controller.py', 'manifest.json', 'plan.json', 'result.json']:
            path = guarded(P / stage / leaf)
            if path.exists(): paths.add(path)
    for name in positive + controls + ['dispatch071red003', 'dispatch071red004', 'dispatch071dev001', 'dispatch071dev003']:
        paths.add(guarded(P / 'dispatch-compiled-retention071' / name / 'plan.json'))
    require_closed(load(E / 'evaluation-dispatch071-result001/receipt.json'), load(E / 'evaluation-dispatch071-result001-source-after.json'), {0})
    quality = load(E / 'current-native-quality-019.json')
    verify(R, E, quality['files_manifest'])
    virtual = []
    for name in positive:
        retention = load(P / 'dispatch-compiled-retention071' / name / 'plan.json')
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
        manifest = dict(format='core038.evaluation-dispatch-retention071.v1', entries=entries,
            members=members, directories=list(directories.values()), archive_bytes=len(archive),
            archive_sha256=sha(archive), external_base_commit=BASE,
            scope='Complete recorded071 source/extraction/translation/proof/control evidence through result001. Both complete1631-file private Rust subjects, all generated and independent model sources, full original/invalid raw proof terms, actual failed source/type/axiom controls and original setup/development failures are retained. The early controller reconstructions are explicitly post-termination rather than original at-run capture. Complete compiler-library manifests and restoration controllers are retained; compiled libraries/tool caches and redundant gzip transports remain privately preserved, not inherited application authority. Unchanged dependencies are in the exact external Git parent. Opaque private Git/index backups and protected historical artifacts are excluded.',
            restoration='Inspect this complete standard manifest first. Recreate indexed directories in staging, restore every tar blob to all indexed raw paths with exact SHA/bytes/mode/owner/timestamps, and verify identities before historical raw-only consumers. Complete raw proof bytes are retained. The complete private gzip transports are redundant storage encodings, excluded from this public archive. Restore the indexed raw paths before historical raw-only consumers. Restore unchanged repository dependencies from the exact external base. Rebuild compiler caches from the complete source projects/commands and pinned SDK/compiler; no application proof authority is inherited from caches.',
            whole_product_complete=False)
        guarded(S / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        sync_retained([S / 'manifest.json', S / 'inputs.tar.xz'], [S, S.parent])
    manifest = load(S / 'manifest.json')
    validate(S, manifest)
    if mode == 'publish':
        require_closed(load(E / 'evaluation-dispatch071-retain-pack001/receipt.json'),
            load(E / 'evaluation-dispatch071-retain-pack001-source-after.json'), {0})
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
