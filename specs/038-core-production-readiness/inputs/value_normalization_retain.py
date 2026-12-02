"""Lossless current candidate, original endpoint products and explicit published baseline reuse."""
import gzip
import hashlib
import io
import json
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
from runner import read, guarded as base_guarded
from phase_profile_logic import require_closed
from source_manifest import verify
from endpoint_retain import digest


def guarded(path):
    path = Path(path)
    if any(part in {'parameters.bin', 'compression_prover_key.bin'} for part in path.parts):
        raise ValueError('ProtectedRetentionPath')
    return base_guarded(path)


def walk(path):
    path = guarded(path)
    if path.is_symlink():
        raise ValueError('RetentionSymlink')
    if path.is_dir():
        for child in sorted(path.iterdir()):
            # Guard every child name before its first metadata operation.
            yield from walk(guarded(child))
    elif path.is_file():
        yield path
    else:
        raise ValueError('RetentionSpecialFile')

sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))
stage = guarded(P / 'value-normalization-retention001')
mode = sys.argv[1]
assert mode in ['pack', 'publish']
quality = load(E / 'current-native-quality-017.json')
verify(R, E, quality['files_manifest'])
old = guarded(E / 'endpoint-locality-pilot-001')
old_manifest_raw = read(old / 'manifest.json.gz')
assert old_manifest_raw == subprocess.check_output(['git', 'show',
    'c11213dac84b659ff6063fac7ac3b457abd4217b:' + str((old / 'manifest.json.gz').relative_to(R))], cwd=R)
with gzip.GzipFile(fileobj=io.BytesIO(old_manifest_raw)) as stream:
    old_raw = stream.read(32 * 1024**2 + 1)
assert len(old_raw) <= 32 * 1024**2
old_manifest = json.loads(old_raw)
assert digest(old / 'inputs.tar.xz') == (old_manifest['archive_bytes'], old_manifest['archive_sha256'])
assert old_manifest['archive_sha256'] == 'c9e417974dc1ed6d95c7cf4afb99c781f90f7f80cb3a88c8cbddc8f501bc8c53'
old_entries = {row['path']: row for row in old_manifest['entries']}
with tarfile.open(old / 'inputs.tar.xz', 'r:xz') as tar:
    assert tar.getnames() == [row['name'] for row in old_manifest['members']]
    for row in old_manifest['members']:
        with tar.extractfile(row['name']) as stream:
            data = stream.read(32 * 1024**2 + 1)
        assert (len(data), sha(data)) == (row['bytes'], row['sha256'])

if mode == 'pack':
    stage.mkdir(mode=0o700, exist_ok=False)
    guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
    paths = [stage / 'controller.py']
    for root in [P / 'endpoint-projects/endpoint051value',
                 P / 'value-normalization-source001', P / 'value-normalization-counter-source001',
                 P / 'value-normalization-float-control001', P / 'value-normalization-endpoint001',
                 P / 'value-normalization-coverage001',
                 P / 'tmp/value-normalization051-candidate-n256-h8']:
        paths.extend(walk(root))
    imports = []
    for path in walk(P / 'endpoint-projects/endpoint050base'):
        row = old_entries[str(path)]
        assert digest(path) == (row['bytes'], row['sha256'])
        assert stat.S_IMODE(guarded(path).stat().st_mode) == row['mode']
        imports.append({**row, 'external_archive': str((old / 'inputs.tar.xz').relative_to(R)),
                        'external_archive_sha256': old_manifest['archive_sha256']})
    names = [
        'allocation-phase30-red001', 'allocation-phase30-green001',
        'allocation-phase31-red001', 'allocation-phase31-green001',
        'value-normalization-work-red001', 'value-normalization-work-red002',
        'value-normalization-green001', 'value-normalization-green002',
        'value-normalization-float-red001', 'value-normalization-feature-green001',
        'value-normalization-counter-clippy001', 'value-normalization-quality-write001',
        'canonical-038', 'canonical-039', 'canonical-040', 'canonical-041',
        'value-normalization-endpoint-prepare001', 'value-normalization-endpoint-build001',
        'value-normalization-baseline-run001', 'value-normalization-baseline-restart001',
        'value-normalization-baseline-preserve001', 'value-normalization-candidate-run001',
        'value-normalization-candidate-restart001', 'value-normalization-endpoint-compare001',
        'value-normalization-coverage-collect001', 'value-normalization-final-native-check001',
    ]
    closures = []
    for name in names:
        receipt_raw = read(E / name / 'receipt.json')
        after_raw = read(E / (name + '-source-after.json'))
        receipt, after = json.loads(receipt_raw), json.loads(after_raw)
        if name in ['canonical-038', 'canonical-040']:
            assert receipt['exit_code'] == -9 and receipt['stop_reason'] == 'WallLimit'
            assert receipt['tree_empty'] and receipt['group_empty'] and not receipt['leftovers_killed']
            assert after['source_unchanged']
        else:
            codes = {101} if name in ['value-normalization-work-red001', 'value-normalization-work-red002', 'value-normalization-float-red001'] else {1} if name in ['canonical-039', 'allocation-phase30-red001', 'allocation-phase31-red001'] else {0}
            require_closed(receipt, after, codes)
        closures.append({'run': name, 'exit_code': receipt['exit_code'], 'stop_reason': receipt['stop_reason'],
                         'receipt_sha256': sha(receipt_raw), 'source_after_sha256': sha(after_raw)})
        paths.extend(walk(E / name))
        paths.extend([E / (name + '-subject.json'), E / (name + '-source-after.json')])
        subject = load(E / (name + '-subject.json'))
        table = guarded(E / subject['files_manifest']['path'])
        paths.append(table if table.exists() else guarded(Path(str(table) + '.gz')))
    for name in ['value-normalization-test-source001',
                 'value-normalization-endpoint-controller-source001',
                 'value-normalization-endpoint-controller-source002',
                 'value-normalization-endpoint-controller-source003',
                 'value-normalization-manifest-preservation-source001',
                 'value-normalization-endpoint-plan-source001',
                 'allocation-phase30-source-001', 'allocation-phase31-source-001',
                 'published-record-preservation-value051002-source001']:
        paths.extend(walk(E / name))
    for path in guarded(F / 'inputs').iterdir():
        if path.name.startswith(('value_normalization_', 'value-normalization-', 'allocation-phase30',
                                 'allocation-phase31', 'test_allocation_phase30', 'test_allocation_phase31',
                                 'published_record_preserve051002', 'published-record-preservation-value051002',
                                 'cache-library-preservation-value051003')):
            paths.append(path)
    paths.extend([F / 'inputs/run.py', F / 'inputs/endpoint_baseline.py',
                  F / 'inputs/endpoint_main.rs', F / 'inputs/endpoint_ld8.rs',
                  F / 'inputs/performance-baseline-001.json', F / 'coverage.json.gz',
                  E / 'current-native-quality-017.json',
                  E / 'value-normalization-source-001.json',
                  E / 'value-normalization-counter-source-001.json',
                  E / 'value-normalization-counter-review-001.json',
                  E / 'value-normalization-review-001.json',
                  E / 'value-normalization-endpoint-cost-001.json',
                  E / 'value-normalization-baseline-preservation-001.json',
                  E / 'value-normalization-coverage-001.json',
                  E / 'endpoint-manifest-preservation005-plan.json',
                  E / 'published-record-preservation-value051002-plan.json',
                  E / 'cache-library-preservation-value051003-plan.json'])
    for rel in quality['native_input_changes_since_canonical037'] + quality['native_inputs_added_since_canonical037']:
        paths.append(R / rel)
    entries, payloads = [], {}
    for path in sorted(set(paths), key=str):
        path = guarded(path)
        size, checksum = digest(path)
        assert size <= 32 * 1024**2
        member = checksum + '.payload'
        payloads.setdefault(member, path)
        entries.append({'path': str(path), 'bytes': size, 'sha256': checksum,
                        'mode': stat.S_IMODE(path.stat().st_mode), 'archive_member': member})
    members = []
    with tarfile.open(guarded(stage / 'inputs.tar.xz'), 'w:xz', preset=8) as tar:
        for member, path in sorted(payloads.items(), key=lambda row: str(row[1])):
            size, checksum = digest(path)
            info = tarfile.TarInfo(member)
            info.size, info.mode, info.mtime = size, 0o600, 0
            with guarded(path).open('rb') as stream:
                tar.addfile(info, stream)
            members.append({'name': member, 'bytes': size, 'sha256': checksum})
    size, checksum = digest(stage / 'inputs.tar.xz')
    manifest = {
        'format': 'core038.value-normalization-retention.v1',
        'entries': entries, 'members': members, 'published_baseline_imports': imports,
        'closures': closures, 'archive_bytes': size, 'archive_sha256': checksum,
        'controller_sha256': sha(read(Path(__file__))),
        'candidate_native_source_manifest': quality['files_manifest'],
        'candidate_native_git_parent': load(E / 'value-normalization-endpoint-build001-subject.json')['git_commit'],
        'baseline_archive_git_commit': 'c11213dac84b659ff6063fac7ac3b457abd4217b',
        'baseline_archive_sha256': old_manifest['archive_sha256'],
        'whole_product_complete': False,
        'restoration': 'Restore entries from their complete content-addressed standard tar member with recorded original path/mode/byte count/SHA. Published baseline imports use the explicitly named existing050 archive/member, reverified against published Git and every complete payload. Baseline original root files are additionally inside the complete preserved standard tar/xz and its original-path/mode/directory manifest. Candidate root originals and all timings are complete entries. Current native sources are pinned to the compiled Git parent and complete source table; changed source files, actual source frames and float-control code are included. Historical failed attempts retain failures; no full native/library/compiler/heap or P1-P8/release acceptance follows.',
        'scope': 'Complete current candidate project/build logs/executable; explicit fully verified reuse of published normal050 project/executable; all baseline/candidate original operation, journal, support, response, history, final-state, timing and actual-restart products; actual source/float-control frames, current native changed files/tests, current catalogue, controls and full failure/success receipts. Reproducible compiled-library caches and SDKs are excluded. This does not claim whole historical source-to-binary attestation or whole-product completion.',
    }
    guarded(stage / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
else:
    require_closed(load(E / 'value-normalization-retain001/receipt.json'),
                   load(E / 'value-normalization-retain001-source-after.json'), {0})
    manifest = load(stage / 'manifest.json')
    assert manifest['controller_sha256'] == sha(read(Path(__file__)))

assert digest(stage / 'inputs.tar.xz') == (manifest['archive_bytes'], manifest['archive_sha256'])
with tarfile.open(stage / 'inputs.tar.xz', 'r:xz') as tar:
    assert tar.getnames() == [row['name'] for row in manifest['members']]
    for row in manifest['members']:
        with tar.extractfile(row['name']) as stream:
            data = stream.read(32 * 1024**2 + 1)
        assert (len(data), sha(data)) == (row['bytes'], row['sha256'])
for row in manifest['entries']:
    assert digest(Path(row['path'])) == (row['bytes'], row['sha256'])
    assert stat.S_IMODE(guarded(Path(row['path'])).stat().st_mode) == row['mode']
for row in manifest['published_baseline_imports']:
    assert old_entries[row['path']]['archive_member'] == row['archive_member']
    assert digest(Path(row['path'])) == (row['bytes'], row['sha256'])
    assert stat.S_IMODE(guarded(Path(row['path'])).stat().st_mode) == row['mode']

if mode == 'publish':
    from run import select_profile, select_allocation
    from runner import GateRunner37
    profile, expected = select_profile(F, 'production-evidence160')
    runner = GateRunner37(profile_path=profile, expected_sha=expected,
                          allocation_path=select_allocation(F, 'phase31'))
    runner.control_paths = (F, R / 'docs/production.md', R / 'scripts/check-boundary.sh',
        R / 'scripts/tests/test_check_boundary.sh', R / 'crates/behavior-cli/src/lib.rs',
        R / 'crates/behavior-cli/tests/cli_delivery.rs')
    encoded = gzip.compress(read(stage / 'manifest.json'), compresslevel=9, mtime=0)
    usage = runner._growth('final')
    assert usage['artifacts'] + manifest['archive_bytes'] + len(encoded) + 262144 <= runner.limits['evidence_bytes'], 'ValueNormalizationRetentionHeadroom'
    out = guarded(E / 'value-normalization-pilot-001')
    out.mkdir(mode=0o700, exist_ok=False)
    guarded(out / 'inputs.tar.xz').write_bytes(read(stage / 'inputs.tar.xz'))
    guarded(out / 'manifest.json.gz').write_bytes(encoded)
    assert digest(out / 'inputs.tar.xz') == (manifest['archive_bytes'], manifest['archive_sha256'])

print(json.dumps({'mode': mode, 'paths': len(manifest['entries']),
                  'payloads': len(manifest['members']), 'published_baseline_imports': len(manifest['published_baseline_imports']),
                  'archive_bytes': manifest['archive_bytes'], 'all_payloads_verified': True,
                  'whole_product_complete': False}))
