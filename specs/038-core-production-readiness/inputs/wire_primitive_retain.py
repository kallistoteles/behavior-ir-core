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
from wire_primitive_result import derive

LIMIT = 32 * 1024**2
PACKAGE = F / 'evidence/wire-primitive-pilot-001'
FORBIDDEN = {'parameters.bin', 'compression_prover_key.bin', 'compiled', 'imports', 'probe.exe', 'link-smoke'}
ROOTS = [
    *['typing-extractions/' + name for name in ['wire055001', 'wire055mut001', 'wire055benign001']],
    *['typing-translations/' + name for name in ['wire055002', 'wire055mut002', 'wire055benign002']],
    *['wire-primitive-proofs/' + name for name in ['wire055proof001', 'wire055smoke002', 'wire055proof002',
        'wire055mutproof001', 'wire055benignproof001', 'wire055weak001', 'wire055axiom001']],
    *['wire-source-variants/' + name for name in ['wire055mut001', 'wire055benign001']],
    'wire-generated-fence001', 'wire-generated-control001',
    *['wire-native-control00' + str(number) for number in range(1, 5)],
    *['checker-dedup-eval05500' + str(number) for number in range(1, 4)],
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
    index = load(F / 'evidence/native-primitive-increment-001.json')['retention']
    raw = read(F / index['manifest']['path'])
    assert sha(raw) == index['manifest']['sha256']
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
        decoded = stream.read(LIMIT + 1)
    assert len(decoded) <= LIMIT
    prior = json.loads(decoded)
    archive_path = F / 'evidence/native-primitive-pilot-001/inputs.tar.xz'
    assert sha(read(archive_path)) == index['archive_sha256'] == prior['archive_sha256']
    current = load(P / 'wire-primitive-proofs/wire055proof002/subject.json')['application_imports']['entries']
    reference = next(subject for subject in prior['proof_subjects'] if subject['run'] == 'native-primitive-proof001')
    with tarfile.open(archive_path, 'r:xz') as tar:
        member = tar.getmember(reference['archive_member'])
        assert member.isfile() and member.size == reference['bytes'] <= LIMIT
        with tar.extractfile(member) as stream:
            subject_raw = stream.read(LIMIT + 1)
    assert (len(subject_raw), sha(subject_raw)) == (reference['bytes'], reference['sha256'])
    assert json.loads(subject_raw)['application_imports']['entries'] == current
    benign = load(P / 'wire-primitive-proofs/wire055benignproof001/subject.json')['application_imports']['entries']
    assert benign == current
    return dict(manifest=index['manifest'], archive_path=str(archive_path.relative_to(F)),
                archive_sha256=index['archive_sha256'], backend_source_files=index['backend_library_source_files'],
                compiled_backend_file_bindings=len(current),
                scope='Exact unchanged backend/library identity catalogue and complete Lean/build sources are reused from the checked public049 archive, like locked SDK/compiler inputs. Current application proofs are freshly checked; no old application proof acceptance is inherited.')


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
    assert mode in ['pack', 'check']
    assert derive() == load(F / 'evidence/wire-primitive-001.json')
    rows, library = collect(), backend_reference()
    archive = guarded(PACKAGE / 'inputs.tar.xz')
    manifest_path = guarded(PACKAGE / 'manifest.json.gz')
    if mode == 'pack':
        guarded(PACKAGE).mkdir(mode=0o700, exist_ok=False)
        with tarfile.open(archive, 'x:xz', preset=8) as tar:
            for row in rows:
                raw = read(P / row['path'])
                assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
                member = tarfile.TarInfo(row['path'])
                member.size, member.mode, member.mtime = len(raw), row['mode'], 0
                tar.addfile(member, io.BytesIO(raw))
        manifest = dict(format='core038.wire-primitive-retention.v1', files=rows,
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
            raise AssertionError('WireRetentionControlEscaped:' + mutation)
    print(json.dumps(dict(files=len(rows), archive_bytes=manifest['archive']['bytes'],
                          archive_sha256=manifest['archive']['sha256'], omission_rejected=True,
                          corruption_rejected=True, whole_product_complete=False)))


if __name__ == '__main__':
    main()
