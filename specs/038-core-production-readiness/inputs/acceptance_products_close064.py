"""Recheck and retain the actual acceptance-product allocation diagnosis."""
import copy
import gzip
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
from runner import read, guarded
from phase_profile_logic import require_closed
from source_manifest import verify as verify_sources
from endpoint_baseline import checked, executable_digest, validate_result
from endpoint_hash_compare import compare

LIMIT = 32 * 1024**2
W = P / 'acceptance-allocation064002'
INDEX = E / 'acceptance-products-064.json'
PRIVATE = P / 'acceptance-package064001'
PUBLIC = E / 'acceptance-products-pilot-064'
ROOTS = ['acceptance-products064001', 'acceptance-allocation064001', 'acceptance-allocation064002',
         'tmp/acceptance-products064-baseline1', 'tmp/acceptance-products064-baseline2',
         'tmp/acceptance-allocation064002', 'acceptance-capacity-diagnostic064001',
         'acceptance-archive-capacity064001', 'allocation-phase38-source001']
FORBIDDEN = {'parameters.bin', 'compression_prover_key.bin', 'target', 'compiled', 'imports'}
sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))


def closed(run, codes):
    raw = read(E / run / 'receipt.json')
    after = read(E / (run + '-source-after.json'))
    receipt = json.loads(raw)
    require_closed(receipt, json.loads(after), codes)
    return dict(run=run, exit_code=receipt['exit_code'], receipt_sha256=sha(raw), source_after_sha256=sha(after))


def derive():
    closures = [closed(run, {code}) for run, code in [
        ('acceptance-products-baseline1-run001', 0), ('acceptance-products-baseline1-budget001', 1),
        ('acceptance-products-baseline2-run001', 0), ('acceptance-products-baseline2-budget001', 1),
        ('acceptance-allocation-prepare001', 0), ('acceptance-allocation-prepare002', 0),
        ('acceptance-allocation-build002', 0), ('acceptance-allocation-run002', 0),
        ('acceptance-allocation-compare001', 0), ('allocation-phase38-red001', 1),
        ('allocation-phase38-green001', 0)]]
    failed = load(E / 'acceptance-allocation-build001/receipt.json')
    after = load(E / 'acceptance-allocation-build001-source-after.json')
    assert failed['exit_code'] == -9 and failed['stop_reason'] == 'CacheGrowthLimit'
    assert failed['tree_empty'] and failed['group_empty'] and not failed['leftovers_killed'] and after['source_unchanged']
    quality = load(E / 'current-native-quality-017.json')
    verify_sources(R, E, quality['files_manifest'])
    plan = load(F / 'inputs/acceptance-products-plan-064.json')
    project, subject = checked(plan['project'])
    build = load(project / 'build-result.json')
    assert executable_digest(project / 'endpoint.exe') == build['binary_sha256'] == plan['binary_sha256']
    assert sha(read(project / 'subject.json')) == build['subject_sha256']
    assert load(E / (plan['build_run'] + '-subject.json'))['files_manifest'] == quality['files_manifest']
    baselines = []
    for label in plan['repeat_labels']:
        stored = load(P / 'acceptance-products064001' / (label + '-run.json'))
        original = read(Path(stored['root']) / 'result.json')
        assert sha(original) == stored['native_result_sha256'] and json.loads(original) == stored['native_result']
        assert stored['controller_sha256'] == sha(read(F / 'inputs/acceptance_products_diagnosis.py'))
        assert stored['plan_sha256'] == sha(read(F / 'inputs/acceptance-products-plan-064.json'))
        assert stored['binary_sha256'] == plan['binary_sha256']
        validate_result(stored['native_result'], plan['case'])
        budget = load(P / 'acceptance-products064001' / (label + '-budget.json'))
        times = [row['complete_ns'] for row in stored['native_result']['samples']]
        assert budget['complete_ns'] == times and budget['limit_ns'] == plan['diagnostic_limit_ns']
        assert budget['source_result_sha256'] == sha(read(P / 'acceptance-products064001' / (label + '-run.json')))
        assert not budget['all_within_budget'] and not all(value <= budget['limit_ns'] for value in times)
        baselines.append(dict(label=label, samples=stored['native_result']['samples'], binary_sha256=stored['binary_sha256']))
    allocation_subject = load(W / 'subject.json')
    assert allocation_subject['native_source_manifest'] == quality['files_manifest']
    assert allocation_subject['controller_sha256'] == sha(read(F / 'inputs/acceptance_allocation064_retry.py'))
    assert allocation_subject['plan_sha256'] == sha(read(F / 'inputs/acceptance-allocation-plan-064.json'))
    for row in allocation_subject['sources']:
        raw = read(W / row['path'])
        assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
    original = read(W / 'source-before.rs').decode()
    assert original.encode() == read(F / 'inputs/endpoint_main.rs')
    changed = original
    for old, new in allocation_subject['patches']:
        assert changed.count(old) == 1
        changed = changed.replace(old, new, 1)
    assert len(allocation_subject['patches']) == 6
    assert read(W / 'src/main.rs') == changed.encode() + b'\n' + read(F / 'inputs/acceptance_allocation_probe064.rs')
    restored = changed
    for old, new in reversed(allocation_subject['patches']):
        assert restored.count(new) == 1
        restored = restored.replace(new, old, 1)
    assert restored == original
    built = load(W / 'build-result.json')
    assert built['subject_sha256'] == sha(read(W / 'subject.json')) and built['release_flags_observed']
    assert executable_digest(W / 'endpoint.exe') == built['binary_sha256'] != plan['binary_sha256']
    allocation_result = load(W / 'run-result.json')
    assert allocation_result == load(P / 'tmp/acceptance-allocation064002/result.json')
    validate_result(allocation_result, plan['case'])
    original_files = compare(P / 'tmp/acceptance-products064-baseline1', P / 'tmp/acceptance-products064-baseline2')
    assert original_files == compare(P / 'tmp/acceptance-products064-baseline1', P / 'tmp/acceptance-allocation064002')
    comparison = load(E / 'acceptance-allocation-064.json')
    assert comparison['identical_original_files'] == original_files and len(original_files) == 17
    assert comparison['allocation_samples'] == allocation_result['samples']
    for row in allocation_result['samples']:
        assert set(row['diagnostic_allocations']) == {'prepare', 'commit', 'delivery'}
        for metrics in row['diagnostic_allocations'].values():
            assert set(metrics) == {'allocated_bytes', 'allocation_calls', 'reallocation_calls', 'reallocation_requested_bytes'}
            assert all(type(value) is int and value > 0 for value in metrics.values())
    retry = load(E / 'acceptance-allocation-retry064001.json')
    original_controller = read(F / 'inputs/acceptance_allocation064.py').decode()
    for old, new, count in retry['patches']:
        assert original_controller.count(old) == count
        original_controller = original_controller.replace(old, new)
    assert original_controller.encode() == read(F / 'inputs/acceptance_allocation064_retry.py')
    frame = load(E / 'allocation-phase38-source001.json')
    source = read(Path(frame['before_path'])).decode()
    assert sha(source.encode()) == frame['before_sha256']
    for old, new in frame['patches']:
        assert source.count(old) == 1
        source = source.replace(old, new, 1)
    assert source.encode() == read(F / 'inputs/run.py') == read(Path(frame['after_path']))
    assert sha(source.encode()) == frame['after_sha256']
    assert b'Ran 6 tests' in read(E / 'allocation-phase38-green001/stderr.txt')
    preservation = load(E / 'acceptance-capacity064001-plan.json')
    assert preservation['controller_sha256'] == sha(read(F / 'inputs/acceptance_capacity064.py'))
    for row in preservation['rows']:
        assert not guarded(Path(row['path'])).exists()
        encoded = read(Path(row['gzip_path']))
        assert (len(encoded), sha(encoded)) == (row['gzip_bytes'], row['gzip_sha256'])
        with gzip.GzipFile(fileobj=io.BytesIO(encoded)) as stream:
            raw = stream.read(LIMIT + 1)
        assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
    archived = load(E / 'acceptance-archive-capacity064001-plan.json')
    assert not guarded(Path(archived['path'])).exists()
    reference = load(Path(archived['archive_reference']))
    archive_raw = read(Path(reference['private_mirror']))
    assert (len(archive_raw), sha(archive_raw)) == (reference['bytes'], reference['sha256'])
    assert archive_raw == subprocess.check_output(reference['restore_argv'], cwd=R)
    with tarfile.open(fileobj=io.BytesIO(archive_raw), mode='r:xz') as tar:
        member = tar.getmember(archived['archive_member'])
        assert member.isfile() and member.size == archived['bytes'] <= LIMIT
        with tar.extractfile(member) as stream:
            raw = stream.read(LIMIT + 1)
        assert (len(raw), sha(raw)) == (archived['bytes'], archived['sha256'])
    return dict(format='core038.acceptance-products-diagnosis-result.v1', closures=closures,
                original_failed_build=dict(run='acceptance-allocation-build001', exit_code=-9, stop_reason='CacheGrowthLimit', validation_acceptance=False),
                baselines=baselines, allocation_samples=allocation_result['samples'], identical_original_files=original_files,
                probe_binary_sha256=built['binary_sha256'], native_source_manifest=quality['files_manifest'],
                diagnostic_allocation_requests_only=True, causal_attribution_established=False,
                native_runtime_source_changed=False, production_tasks_closed=15, production_tasks_total=37,
                full_original_eight_and_external_safety_excluded=True, whole_product_complete=False)


def collect():
    files, directories = [], []
    for relative in ROOTS:
        root = guarded(P / relative)
        assert root.is_dir()
        for directory, dirs, names in os.walk(root, followlinks=False):
            dirs[:] = sorted(name for name in dirs if name not in FORBIDDEN)
            directory = guarded(Path(directory))
            info = directory.lstat()
            assert stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
            directories.append(dict(path=str(directory.relative_to(P)), mode=stat.S_IMODE(info.st_mode)))
            for name in sorted(names):
                if name in FORBIDDEN:
                    continue
                path = guarded(directory / name)
                info = path.lstat()
                assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_size <= LIMIT
                raw = read(path)
                files.append(dict(path=str(path.relative_to(P)), bytes=len(raw), sha256=sha(raw), mode=stat.S_IMODE(info.st_mode)))
    files.sort(key=lambda row: row['path'])
    directories.sort(key=lambda row: row['path'])
    assert len({row['path'] for row in files}) == len(files) <= 4096
    assert sum(row['bytes'] for row in files) <= 256 * 1024**2
    return files, directories


def verify_archive(path, manifest):
    expected = {row['path']: row for row in manifest['files']}
    assert len(expected) == len(manifest['files'])
    seen = set()
    with tarfile.open(path, 'r:xz') as tar:
        for member in tar:
            assert member.isfile() and member.name in expected and member.name not in seen
            assert not (set(Path(member.name).parts) & FORBIDDEN)
            row = expected[member.name]
            assert member.size == row['bytes'] <= LIMIT and member.mode == row['mode']
            with tar.extractfile(member) as stream:
                raw = stream.read(LIMIT + 1)
            assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
            seen.add(member.name)
    assert seen == set(expected)


def main():
    mode = sys.argv[1]
    assert mode in ['index', 'pack', 'publish', 'check']
    result = derive()
    if mode == 'index':
        assert not guarded(INDEX).exists()
        guarded(INDEX).write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(dict(identical_original_files=17, fresh_baseline_operations=4, allocation_operations=2, whole_product_complete=False)))
        return
    assert result == load(INDEX)
    files, directories = collect()
    package = PUBLIC if mode == 'check' else PRIVATE
    archive = guarded(package / 'inputs.tar.xz')
    if mode == 'pack':
        guarded(package).mkdir(mode=0o700, exist_ok=False)
        with tarfile.open(archive, 'x:xz', preset=8) as tar:
            for row in files:
                raw = read(P / row['path'])
                assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
                member = tarfile.TarInfo(row['path'])
                member.size, member.mode, member.mtime = len(raw), row['mode'], 0
                tar.addfile(member, io.BytesIO(raw))
        manifest = dict(format='core038.acceptance-products-retention.v1', files=files, directories=directories,
                        archive=dict(bytes=archive.stat().st_size, sha256=sha(read(archive))),
                        native_source_git='75b563f49e92d957b441d6b56d9ff6cc0937722a',
                        native_source_manifest=result['native_source_manifest'], index_sha256=sha(read(INDEX)),
                        controller_sha256=sha(read(Path(__file__))),
                        restoration='Recreate the recorded private-root-relative directories with their modes; restore each complete tar member and verify bytes/SHA/mode before raw-only consumers. Native production sources are unchanged and pinned to the named Git commit and complete1630-input manifest. Historical proof export restoration uses the separately published complete gzip/archive ledgers. No failed attempt becomes accepted.',
                        whole_product_complete=False)
        guarded(package / 'manifest.json.gz').write_bytes(gzip.compress(json.dumps(manifest, indent=2).encode(), mtime=0))
    with gzip.GzipFile(fileobj=io.BytesIO(read(package / 'manifest.json.gz'))) as stream:
        raw = stream.read(LIMIT + 1)
    assert len(raw) <= LIMIT
    manifest = json.loads(raw)
    assert manifest['files'] == files and manifest['directories'] == directories
    assert manifest['controller_sha256'] == sha(read(Path(__file__))) and manifest['index_sha256'] == sha(read(INDEX))
    assert (archive.stat().st_size, sha(read(archive))) == (manifest['archive']['bytes'], manifest['archive']['sha256'])
    verify_archive(archive, manifest)
    for mutation in ['omission', 'corruption']:
        wrong = copy.deepcopy(manifest)
        if mutation == 'omission':
            wrong['files'].pop()
        else:
            wrong['files'][0]['sha256'] = '0' * 64
        try:
            verify_archive(archive, wrong)
        except AssertionError:
            pass
        else:
            raise AssertionError('AcceptanceProductsArchiveControlEscaped:' + mutation)
    if mode == 'publish':
        guarded(PUBLIC).mkdir(mode=0o700, exist_ok=False)
        for name in ['inputs.tar.xz', 'manifest.json.gz']:
            guarded(PUBLIC / name).write_bytes(read(PRIVATE / name))
            assert read(PUBLIC / name) == read(PRIVATE / name)
    if mode == 'check':
        for run in ['acceptance-products-index001', 'acceptance-products-pack001', 'acceptance-products-publish001']:
            closed(run, {0})
        child = subprocess.run([sys.executable, '-B', str(F / 'inputs/value_normalization_quality.py'), 'check'], cwd=R, capture_output=True, timeout=300)
        print(child.stdout.decode(), end='')
        print(child.stderr.decode(), end='', file=sys.stderr)
        assert child.returncode == 0
    print(json.dumps(dict(files=len(files), archive_bytes=manifest['archive']['bytes'], archive_sha256=manifest['archive']['sha256'],
                          omission_rejected=True, corruption_rejected=True, native_sources_unchanged=True, whole_product_complete=False)))


if __name__ == '__main__':
    main()
