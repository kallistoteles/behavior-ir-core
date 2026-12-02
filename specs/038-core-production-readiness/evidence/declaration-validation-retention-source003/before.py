"""Standard complete source/proof/CLI retention for the closed 054 increment."""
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

LIMIT = 32 * 1024**2
CASES = ['eval054smoke001', 'eval054smoke002', 'eval054proof001', 'eval054benign001',
         'eval054dropop001', 'eval054scaletype001', 'eval054discard001', 'eval054forget001',
         'eval054ignore001', 'eval054weakroot001', 'eval054axiom001']
FORBIDDEN = {'parameters.bin', 'compression_prover_key.bin', 'compiled'}
PACKAGE = F / 'evidence/declaration-validation-pilot-002'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def collect():
    roots = [P / 'declaration-validation-checks' / name for name in CASES]
    roots += [P / 'declaration-validation-native/eval054native001']
    rows = []
    for root in roots:
        guarded(root)
        for directory, dirs, names in os.walk(root, followlinks=False):
            dirs[:] = sorted(n for n in dirs if n not in FORBIDDEN)
            for name in sorted(names):
                if name in FORBIDDEN:
                    continue
                path = guarded(Path(directory) / name)
                s = path.lstat()
                assert stat.S_ISREG(s.st_mode) and not path.is_symlink()
                raw = read(path)
                rows.append(dict(path=str(path.relative_to(P)), bytes=len(raw),
                                 sha256=sha(raw), mode=stat.S_IMODE(s.st_mode)))
    return sorted(rows, key=lambda x: x['path'])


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
    archive = guarded(PACKAGE / 'inputs.tar.xz')
    manifest_path = guarded(PACKAGE / 'manifest.json.gz')
    rows = collect()
    if mode == 'pack':
        guarded(PACKAGE).mkdir(mode=0o700, exist_ok=False)
        with tarfile.open(archive, 'x:xz', preset=3) as tar:
            for row in rows:
                raw = read(P / row['path'])
                assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
                member = tarfile.TarInfo(row['path'])
                member.size, member.mode, member.mtime = len(raw), row['mode'], 0
                tar.addfile(member, io.BytesIO(raw))
        manifest = dict(format='core038.declaration-validation-retention.v1', files=rows,
                        archive=dict(path='inputs.tar.xz', bytes=archive.stat().st_size,
                                     sha256=sha(read(archive))),
                        excluded='Reproducible compiled caches only. Complete copied sources, proof exports, invalid proofs, checker C source, commands, logs, failed attempts, and all 1235 native requests/responses remain. No raw private evidence is deleted.',
                        controller_sha256=sha(read(Path(__file__))), whole_product_complete=False)
        verify(archive, manifest)
        manifest_path.write_bytes(gzip.compress(json.dumps(manifest, indent=2).encode(), mtime=0))
    with gzip.GzipFile(fileobj=io.BytesIO(read(manifest_path))) as stream:
        decoded = stream.read(LIMIT + 1)
    assert len(decoded) <= LIMIT
    manifest = json.loads(decoded)
    assert manifest['files'] == rows
    assert manifest['archive']['sha256'] == sha(read(archive))
    assert manifest['archive']['bytes'] == archive.stat().st_size
    assert manifest['controller_sha256'] == sha(read(Path(__file__)))
    verify(archive, manifest)
    # Actual public archive against deliberately omitted/corrupt manifest entries.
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
            raise AssertionError('RetentionControlEscaped:' + mutation)
    print(json.dumps(dict(files=len(rows), archive_bytes=manifest['archive']['bytes'],
                          archive_sha256=manifest['archive']['sha256'],
                          omission_rejected=True, corruption_rejected=True,
                          whole_product_complete=False)))


if __name__ == '__main__':
    main()
