"""Standard complete archive of 055 sources, proofs, controls and failures."""
import copy
import gzip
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
from command_scalar_result import derive

LIMIT = 32 * 1024**2
PACKAGE = F / 'evidence/command-scalar-pilot-001'
PRIVATE_PACKAGE = P / 'command-scalar-package001'
FORBIDDEN = {'parameters.bin', 'compression_prover_key.bin', 'compiled', 'imports', 'probe.exe', 'link-smoke'}
ROOTS = [
    *['typing-extractions/' + name for name in ['command058001', 'command058mut001', 'command058benign001']],
    *['typing-translations/' + name for name in ['command058mut002', 'command058mut003', 'command058benign002']],
    *['command-scalar-proofs/' + name for name in ['command058smoke001', 'command058smoke002',
        'command058proof001', 'command058proof002', 'command058mutproof001',
        'command058benignproof001', 'command058weak001', 'command058axiom001']],
    *['command-source-variants/' + name for name in ['command058mut001', 'command058benign001']],
    'command-generated-fence001', 'command-scalar-audits001', 'command-native-control001',
]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(read(guarded(path)))


def collect():
    rows = []
    for relative in ROOTS:
        root = guarded(P / relative)
        assert root.is_dir()
        for directory, dirs, names in os.walk(root, followlinks=False):
            dirs[:] = sorted(n for n in dirs if n not in FORBIDDEN)
            for name in sorted(names):
                if name in FORBIDDEN:
                    continue
                path = guarded(Path(directory) / name)
                s = path.lstat()
                assert stat.S_ISREG(s.st_mode) and not path.is_symlink()
                raw = read(path)
                rows.append(dict(path=str(path.relative_to(P)), bytes=len(raw), sha256=sha(raw),
                                 mode=stat.S_IMODE(s.st_mode)))
                assert len(rows) <= 16384
    rows.sort(key=lambda row: row['path'])
    assert len({row['path'] for row in rows}) == len(rows)
    assert sum(row['bytes'] for row in rows) <= 256 * 1024**2
    return rows


def backend_reference():
    from wire_primitive_retain import backend_reference as previous_backend_reference
    reference = previous_backend_reference()
    expected = load(P / 'wire-primitive-proofs/wire055proof002/subject.json')['application_imports']['entries']
    for name in ['command058proof002', 'command058benignproof001']:
        assert load(P / 'command-scalar-proofs' / name / 'subject.json')['application_imports']['entries'] == expected
    return reference


def verify(archive, manifest):
    expected = {row['path']: row for row in manifest['files']}
    assert len(expected) == len(manifest['files'])
    seen = set()
    with tarfile.open(archive, 'r:xz') as tar:
        for member in tar:
            assert member.isfile() and member.name in expected and member.name not in seen
            assert not (set(Path(member.name).parts) & FORBIDDEN)
            row = expected[member.name]
            assert member.size == row['bytes'] <= LIMIT and member.mode == row['mode']
            with tar.extractfile(member) as stream:
                raw = stream.read(LIMIT + 1)
            assert len(raw) == row['bytes'] and sha(raw) == row['sha256']
            seen.add(member.name)
    assert seen == set(expected)


def main():
    mode = sys.argv[1]
    assert mode in ['pack', 'publish', 'check']
    assert derive() == load(F / 'evidence/command-scalar-001.json')
    rows, library = collect(), backend_reference()
    selected_package = PRIVATE_PACKAGE if mode in ['pack', 'publish'] else PACKAGE
    archive = guarded(selected_package / 'inputs.tar.xz')
    manifest_path = guarded(selected_package / 'manifest.json.gz')
    if mode == 'pack':
        guarded(selected_package).mkdir(mode=0o700, exist_ok=False)
        with tarfile.open(archive, 'x:xz', preset=8) as tar:
            for row in rows:
                raw = read(P / row['path'])
                assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
                member = tarfile.TarInfo(row['path'])
                member.size, member.mode, member.mtime = len(raw), row['mode'], 0
                tar.addfile(member, io.BytesIO(raw))
        manifest = dict(format='core038.command-scalar-retention.v1', files=rows,
                        archive=dict(path='inputs.tar.xz', bytes=archive.stat().st_size, sha256=sha(read(archive))),
                        backend_library=library, controller_sha256=sha(read(Path(__file__))),
                        excluded='Reproducible compiled application/probe/smoke caches and locked compiled backend imports only. Complete copied actual-source trees, generated bodies, bridge/models, proof exports, invalid proofs, checker C source, commands, logs and failed subjects are retained. No raw private evidence is deleted.',
                        whole_product_complete=False)
        verify(archive, manifest)
        manifest_path.write_bytes(gzip.compress(json.dumps(manifest, indent=2).encode(), mtime=0))
    with gzip.GzipFile(fileobj=io.BytesIO(read(manifest_path))) as stream:
        decoded = stream.read(LIMIT + 1)
    assert len(decoded) <= LIMIT
    manifest = json.loads(decoded)
    assert manifest['files'] == rows and manifest['backend_library'] == library
    assert manifest['controller_sha256'] == sha(read(Path(__file__)))
    assert (archive.stat().st_size, sha(read(archive))) == (manifest['archive']['bytes'], manifest['archive']['sha256'])
    verify(archive, manifest)
    for mutation in ['omission', 'corruption']:
        wrong = copy.deepcopy(manifest)
        if mutation == 'omission':
            wrong['files'].pop()
        else:
            wrong['files'][0]['sha256'] = '0' * 64
        try:
            verify(archive, wrong)
        except AssertionError:
            pass
        else:
            raise AssertionError('CommandRetentionControlEscaped:' + mutation)
    if mode == 'publish':
        guarded(PACKAGE).mkdir(mode=0o700, exist_ok=False)
        for name in ['inputs.tar.xz', 'manifest.json.gz']:
            guarded(PACKAGE / name).write_bytes(read(selected_package / name))
            assert read(PACKAGE / name) == read(selected_package / name)
    print(json.dumps(dict(files=len(rows), archive_bytes=manifest['archive']['bytes'],
                          archive_sha256=manifest['archive']['sha256'], omission_rejected=True,
                          corruption_rejected=True, whole_product_complete=False)))


if __name__ == '__main__':
    main()
