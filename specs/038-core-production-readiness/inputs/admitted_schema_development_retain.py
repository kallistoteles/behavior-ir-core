"""Keep every development source/failure; this package grants no proof acceptance."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import stat
import sys
import tarfile

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed

sha = lambda raw: hashlib.sha256(raw).hexdigest()
rows = []
for i in range(1, 6):
    run = f'admitted-schema-development{i:03d}'
    require_closed(json.loads(read(F / 'evidence' / run / 'receipt.json')),
                   json.loads(read(F / 'evidence' / (run + '-source-after.json'))), {0 if i == 5 else 1})
    for relative in ['controller.py', 'subject.json', 'project/Core038/AdmittedSchema.lean',
                     'command.json', 'stdout.txt', 'stderr.txt']:
        path = guarded(P / 'schema-context-development' / f'schema060{i:03d}' / relative)
        metadata = path.lstat()
        assert stat.S_ISREG(metadata.st_mode)
        raw = read(path)
        rows.append(dict(path=str(path.relative_to(P)), bytes=len(raw), sha256=sha(raw),
                         mode=stat.S_IMODE(metadata.st_mode)))
assert len(rows) == 30 and sum(row['bytes'] for row in rows) < 1024**2
package = guarded(F / 'evidence/admitted-schema-development-pilot-001')
package.mkdir(mode=0o700, exist_ok=False)
archive = guarded(package / 'inputs.tar.xz')
with tarfile.open(archive, 'x:xz', preset=6) as tar:
    for row in rows:
        raw = read(P / row['path'])
        assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
        member = tarfile.TarInfo(row['path'])
        member.size, member.mode, member.mtime = len(raw), row['mode'], 0
        tar.addfile(member, io.BytesIO(raw))
with tarfile.open(archive, 'r:xz') as tar:
    actual = tar.getmembers()
    assert len(actual) == len(rows)
    for member, row in zip(actual, rows, strict=True):
        assert member.isfile() and member.name == row['path'] and member.size == row['bytes']
        with tar.extractfile(member) as stream:
            raw = stream.read(1024**2 + 1)
        assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
manifest = dict(format='core038.admitted-schema-development-retention.v1', files=rows,
    archive=dict(bytes=archive.stat().st_size, sha256=sha(read(archive))),
    source_imports='Existing independently checked model sources/imports retained in published059; complete Native/compiler/source/evaluation refinement is not claimed.',
    exclusions='Only reproducible development .olean files. Every copied input/controller/command/log, including all four failed sources, is retained.',
    controller_sha256=sha(read(Path(__file__))), development_elaboration_only=True,
    fresh_kernel_acceptance=False, whole_product_complete=False)
guarded(package / 'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest, indent=2).encode(), mtime=0))
print(json.dumps(dict(files=len(rows), archive=manifest['archive'], complete_member_roundtrip=True,
                      development_elaboration_only=True, fresh_kernel_acceptance=False, whole_product_complete=False)))
