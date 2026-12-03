"""Standard complete archive of query sources, proofs, tooling and failures."""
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
from query_evaluation_result import derive

LIMIT = 32 * 1024**2
PACKAGE = F / 'evidence/query-evaluation-pilot-001'
PRIVATE_PACKAGE = P / 'query-evaluation-package001'
FORBIDDEN = {'parameters.bin', 'compression_prover_key.bin', 'compiled', 'imports', 'probe.exe', 'link-smoke', 'QueryEvaluation.olean'}
ROOTS = ['query-evaluation-development/query063001', 'query-evaluation-development/query063002', 'query-evaluation-development/query063003', 'query-evaluation-development/query063004', 'query-evaluation-development/query063005', 'query-evaluation-development/query063006', 'query-evaluation-development/query063007', 'registry-construction-checks/query063proof001', 'registry-construction-checks/query063proof002', 'registry-construction-checks/query063benign001', 'registry-construction-checks/query063events001', 'registry-construction-checks/query063eager001', 'registry-construction-checks/query063order001', 'registry-construction-checks/query063operator001', 'registry-construction-checks/query063phase001', 'registry-construction-checks/query063any001', 'registry-construction-checks/query063bound001', 'registry-construction-checks/query063weak001', 'registry-construction-checks/query063axiom001', 'registry-construction-checks/query063weak002', 'query-evaluation-controls/query063events001', 'query-evaluation-controls/query063eager001', 'query-evaluation-controls/query063order001', 'query-evaluation-controls/query063operator001', 'query-evaluation-controls/query063phase001', 'query-evaluation-controls/query063any001', 'query-evaluation-controls/query063bound001', 'query-evaluation-controls/query063weak001', 'query-evaluation-controls/query063axiom001', 'query-evaluation-controls/query063weak002', 'registry-construction-checks/replaycache063control001', 'registry-construction-checks/replaycache063control002', 'registry-construction-checks/replaycache063control003', 'replay-cache-diagnostic063001', 'query-tool-base063001']


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(path):
    return json.loads(read(guarded(path)))


def restoration_rows():
    rows = {}
    for name in ['query-evaluation-export-preservation063001-plan.json', 'query-evaluation-failed-export-preservation063002-plan.json', 'query-evaluation-baseline-export-preservation063003-plan.json', 'query-evaluation-benign-export-preservation063004-plan.json']:
        for row in load(F / 'evidence' / name)['rows']:
            assert row['gzip_path'] not in rows
            rows[row['gzip_path']] = dict(row, plan='evidence/' + name)
    return rows


def read_artifact(row):
    if 'storage' not in row:
        raw = read(P / row['path'])
    else:
        stored = row['storage']
        encoded = read(P / stored['gzip_path'])
        assert (len(encoded), sha(encoded)) == (stored['bytes'], stored['sha256'])
        with gzip.GzipFile(fileobj=io.BytesIO(encoded)) as stream:
            raw = stream.read(LIMIT + 1)
    assert (len(raw), sha(raw)) == (row['bytes'], row['sha256']) and len(raw) <= LIMIT
    return raw


def collect():
    rows, restorations = [], restoration_rows()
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
                if str(path) in restorations:
                    restored = restorations[str(path)]
                    assert (len(raw), sha(raw)) == (restored['gzip_bytes'], restored['gzip_sha256'])
                    original = guarded(Path(restored['path']))
                    original.relative_to(P)
                    assert not original.exists()
                    row = dict(path=str(original.relative_to(P)), bytes=restored['bytes'], sha256=restored['sha256'],
                               mode=restored['mode'], storage=dict(gzip_path=str(path.relative_to(P)), bytes=len(raw),
                                    sha256=sha(raw), restoration_plan=restored['plan']))
                    read_artifact(row)
                    rows.append(row)
                else:
                    rows.append(dict(path=str(path.relative_to(P)), bytes=len(raw), sha256=sha(raw),
                                     mode=stat.S_IMODE(s.st_mode)))
                assert len(rows) <= 16384
    rows.sort(key=lambda row: row['path'])
    assert len({row['path'] for row in rows}) == len(rows)
    assert sum(row['bytes'] for row in rows) <= 256 * 1024**2
    return rows


def backend_reference():
    subject = load(P / 'registry-construction-checks/query063proof002/subject.json')
    benign = load(P / 'registry-construction-checks/query063benign001/subject.json')
    assert subject['sdk_archive_sha256'] == benign['sdk_archive_sha256']
    return dict(sdk_archive_sha256=subject['sdk_archive_sha256'],
        model_tool_identity=dict(path='inputs/semantic-model-tools.json', sha256=sha(read(F / 'inputs/semantic-model-tools.json'))),
        scope='Complete current pure-model projects, exact expected contracts, owned checker engine/helper/policy/original engine/frame, tool bootstrap metadata, checker Lean/C source and proof exports are retained. The locked SDK/tool identities remain published inputs. No Aeneas application import or earlier application proof acceptance is inherited. Reused compiled imports appear only in explicitly labelled development/diagnostic attempts.',
        export_restoration_plans=[dict(path='evidence/' + name, sha256=sha(read(F / 'evidence' / name)))
            for name in ['query-evaluation-export-preservation063001-plan.json', 'query-evaluation-failed-export-preservation063002-plan.json', 'query-evaluation-baseline-export-preservation063003-plan.json', 'query-evaluation-benign-export-preservation063004-plan.json']])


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
    assert derive() == load(F / 'evidence/query-evaluation-001.json')
    rows, library = collect(), backend_reference()
    selected_package = PRIVATE_PACKAGE if mode in ['pack', 'publish'] else PACKAGE
    archive = guarded(selected_package / 'inputs.tar.xz')
    manifest_path = guarded(selected_package / 'manifest.json.gz')
    if mode == 'pack':
        guarded(selected_package).mkdir(mode=0o700, exist_ok=False)
        with tarfile.open(archive, 'x:xz', preset=8) as tar:
            for row in rows:
                raw = read_artifact(row)
                assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
                member = tarfile.TarInfo(row['path'])
                member.size, member.mode, member.mtime = len(raw), row['mode'], 0
                tar.addfile(member, io.BytesIO(raw))
        manifest = dict(format='core038.query-evaluation-retention.v1', files=rows,
                        archive=dict(path='inputs.tar.xz', bytes=archive.stat().st_size, sha256=sha(read(archive))),
                        toolchain=library, controller_sha256=sha(read(Path(__file__))),
                        excluded='Reproducible compiled application/probe/smoke caches and locked compiled backend imports only. Complete copied generated bodies, bridge/models, complete original raw proof exports losslessly rehydrated from preserved standard gzip before adding to tar, invalid proofs, checker C source, commands, logs and failed subjects are retained. Current pure model projects are complete; this archive makes no native Rust source refinement claim. Standard gzip restoration plans retain exact original paths and identities; no proof data is dropped.',
                        whole_product_complete=False)
        verify(archive, manifest)
        manifest_path.write_bytes(gzip.compress(json.dumps(manifest, indent=2).encode(), mtime=0))
    with gzip.GzipFile(fileobj=io.BytesIO(read(manifest_path))) as stream:
        decoded = stream.read(LIMIT + 1)
    assert len(decoded) <= LIMIT
    manifest = json.loads(decoded)
    assert manifest['files'] == rows and manifest['toolchain'] == library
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
            raise AssertionError('QueryEvaluationRetentionControlEscaped:' + mutation)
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
