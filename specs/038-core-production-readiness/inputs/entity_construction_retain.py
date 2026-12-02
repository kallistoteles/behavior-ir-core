"""Standard complete entity-construction source/proof/native retention."""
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
from entity_construction_controls import CASES
from entity_construction_result import derive
from declaration_validation_retain import verify

LIMIT = 32 * 1024**2
PACKAGE = F / 'evidence/entity-construction-pilot-001'
FORBIDDEN = {'parameters.bin', 'compression_prover_key.bin', 'compiled', 'imports'}
CHECKS = ['entity056smoke001', 'entity056smoke002', 'entity056proof001', 'entity056audit001',
          'entity056proof002', 'entity056proof003', 'entity056benign001']
CHECKS += [base for _, base, _ in CASES] + [base[:-3] + '002' for _, base, _ in CASES]
ROOTS = ['entity-construction-checks/' + name for name in CHECKS]
ROOTS += ['entity-type-diagnostic001', 'entity-construction-controls001',
          'entity056controls002a', 'entity056controls002b', 'entity056controls002c',
          'entity-construction-native/entity056native001', 'entity-construction-native/entity056native002',
          'checker-dedup-entity056001']


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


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
                metadata = path.lstat()
                assert stat.S_ISREG(metadata.st_mode) and not path.is_symlink()
                raw = read(path)
                rows.append(dict(path=str(path.relative_to(P)), bytes=len(raw),
                                 sha256=sha(raw), mode=stat.S_IMODE(metadata.st_mode)))
                assert len(rows) <= 16384
    rows.sort(key=lambda row: row['path'])
    assert len({row['path'] for row in rows}) == len(rows)
    assert sum(row['bytes'] for row in rows) <= 256 * 1024**2
    return rows


def main():
    mode = sys.argv[1]
    assert mode in ['pack', 'check']
    assert derive() == json.loads(read(F / 'evidence/entity-construction-001.json'))
    rows = collect()
    dependency = dict(path='inputs/declaration_validation_retain.py',
                      sha256=sha(read(F / 'inputs/declaration_validation_retain.py')))
    archive, manifest_path = guarded(PACKAGE / 'inputs.tar.xz'), guarded(PACKAGE / 'manifest.json.gz')
    if mode == 'pack':
        guarded(PACKAGE).mkdir(mode=0o700, exist_ok=False)
        with tarfile.open(archive, 'x:xz', preset=8) as tar:
            for row in rows:
                raw = read(P / row['path'])
                assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
                member = tarfile.TarInfo(row['path'])
                member.size, member.mode, member.mtime = len(raw), row['mode'], 0
                tar.addfile(member, io.BytesIO(raw))
        manifest = dict(format='core038.entity-construction-retention.v1', files=rows,
                        archive=dict(path='inputs.tar.xz', bytes=archive.stat().st_size, sha256=sha(read(archive))),
                        verification_dependency=dependency, controller_sha256=sha(read(Path(__file__))),
                        excluded='Reproducible compiled caches only. Complete copied model/controller/expected-type sources, good/invalid proof exports, checker C source, failed subjects, native requests/full expected/actual bytes and grouped-control logs remain. No raw private evidence is deleted.',
                        whole_product_complete=False)
        verify(archive, manifest)
        manifest_path.write_bytes(gzip.compress(json.dumps(manifest, indent=2).encode(), mtime=0))
    with gzip.GzipFile(fileobj=io.BytesIO(read(manifest_path))) as stream:
        decoded = stream.read(LIMIT + 1)
    assert len(decoded) <= LIMIT
    manifest = json.loads(decoded)
    assert manifest['files'] == rows and manifest['verification_dependency'] == dependency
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
            raise AssertionError('EntityRetentionControlEscaped:' + mutation)
    print(json.dumps(dict(files=len(rows), archive_bytes=manifest['archive']['bytes'],
                          archive_sha256=manifest['archive']['sha256'], omission_rejected=True,
                          corruption_rejected=True, whole_product_complete=False)))


if __name__ == '__main__':
    main()
