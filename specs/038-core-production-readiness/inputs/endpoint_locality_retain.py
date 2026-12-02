"""Retain complete diagnostic subjects in a verified standard tar/xz archive."""
import gzip
import hashlib
import json
from pathlib import Path
import stat
import sys
import tarfile

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from phase_profile_logic import require_closed
from source_manifest import verify
from endpoint_retain import digest, walk

sha = lambda data: hashlib.sha256(data).hexdigest()
load = lambda path: json.loads(read(guarded(path)))
stage = guarded(P / 'endpoint-locality-retention001')
plan = load(F / 'inputs/endpoint-locality-diagnosis-001.json')
quality = load(F / plan['quality'])
verify(R, E, quality['files_manifest'])
if sys.argv[1:] == ['pack']:
    stage.mkdir(mode=0o700, exist_ok=False)
    guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
    paths = []
    for folder in [P / 'endpoint-projects/endpoint050base', P / 'endpoint-projects/endpoint050profile',
                   P / 'endpoint-locality-source001', P / 'endpoint-locality-runs001',
                   P / 'tmp/endpoint-locality050-base', P / 'tmp/endpoint-locality050-profile']:
        paths.extend(walk(folder))
    closures = []
    names = ['allocation-phase29-red001', 'allocation-phase29-green001', 'allocation-phase29-green002',
             'allocation-phase29-green003', 'endpoint-locality-base-prepare001', 'endpoint-locality-base-build001',
             'endpoint-locality-base-run001', 'endpoint-locality-budget-red001',
             'endpoint-locality-profile-prepare001', 'endpoint-locality-profile-build001',
             'endpoint-locality-profile-run001', 'endpoint-locality-base-restart001',
             'endpoint-locality-profile-restart001', 'endpoint-locality-compare001']
    for name in names:
        raw = read(E / name / 'receipt.json')
        after = read(E / (name + '-source-after.json'))
        receipt, source = json.loads(raw), json.loads(after)
        if name in ['allocation-phase29-green001', 'allocation-phase29-green002']:
            assert receipt['exit_code'] is None and receipt['stop_reason'] == 'ArtifactGrowthLimit'
            assert receipt['tree_empty'] and receipt['group_empty'] and not receipt['leftovers_killed']
            assert source['source_unchanged']
        else:
            require_closed(receipt, source, {1} if name in ['allocation-phase29-red001', 'endpoint-locality-budget-red001'] else {0})
        closures.append({'run': name, 'exit_code': receipt['exit_code'], 'stop_reason': receipt['stop_reason'],
                         'receipt_sha256': sha(raw), 'source_after_sha256': sha(after)})
        paths.extend([E / name / n for n in ['receipt.json', 'stdout.txt', 'stderr.txt']])
        paths.extend([E / (name + '-source-after.json'), E / (name + '-subject.json')])
    paths.extend(walk(E / 'allocation-phase29-source-001'))
    paths.extend(walk(E / 'endpoint-diagnosis-preservation-source001'))
    for path in guarded(F / 'inputs').iterdir():
        if path.name.startswith(('endpoint_locality_', 'endpoint-locality-', 'endpoint_diagnosis_preserve', 'endpoint_cache_preserve', 'allocation-phase29', 'test_allocation_phase29')):
            paths.append(path)
    paths.extend([F / 'inputs/run.py', F / 'inputs/phase_profile_probe.rs', E / 'endpoint-locality-cost-001.json',
                  E / 'endpoint-locality-source-001.json', E / 'endpoint-locality-source-restored-001.json',
                  E / quality['files_manifest']['path']])
    for row in load(E / 'endpoint-locality-source-001.json')['files']:
        paths.append(R / row['path'])
    entries, payloads = [], {}
    for path in sorted(set(paths), key=str):
        path = guarded(path)
        size, checksum = digest(path)
        assert size <= 32 * 1024**2
        member = checksum + '.payload'
        payloads.setdefault(member, path)
        entries.append({'path': str(path), 'bytes': size, 'sha256': checksum,
                        'mode': stat.S_IMODE(path.stat().st_mode), 'archive_member': member})
    archive = guarded(stage / 'inputs.tar.xz')
    members = []
    with tarfile.open(archive, 'w:xz', preset=8) as tar:
        for member, path in sorted(payloads.items(), key=lambda row: str(row[1])):
            size, checksum = digest(path)
            info = tarfile.TarInfo(member)
            info.size, info.mode, info.mtime = size, 0o600, 0
            with path.open('rb') as stream:
                tar.addfile(info, stream)
            members.append({'name': member, 'bytes': size, 'sha256': checksum})
    size, checksum = digest(archive)
    manifest = {'format': 'core038.endpoint-locality-retention.v1', 'entries': entries, 'members': members,
                'closures': closures, 'archive_bytes': size, 'archive_sha256': checksum,
                'controller_sha256': sha(read(Path(__file__))), 'normal_source_git_commit': plan['native_parent'],
                'normal_native_source_manifest': quality['files_manifest'],
                'scope': 'Complete normal/profile project sources, build logs and distinct executables; all operation/reference/durable/restart outputs; every timing insertion and full source frame; current controls and precursor failures. Unchanged normal native sources are pinned to the published Git revision and rechecked source table. No proof/performance/release acceptance follows.'}
    guarded(stage / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
elif sys.argv[1:] == ['publish']:
    manifest = load(stage / 'manifest.json')
    assert manifest['controller_sha256'] == sha(read(Path(__file__)))
else:
    raise ValueError('EndpointLocalityRetentionMode')
assert digest(stage / 'inputs.tar.xz') == (manifest['archive_bytes'], manifest['archive_sha256'])
with tarfile.open(stage / 'inputs.tar.xz', 'r:xz') as tar:
    assert tar.getnames() == [row['name'] for row in manifest['members']]
    for row in manifest['members']:
        with tar.extractfile(row['name']) as stream:
            raw = stream.read(32 * 1024**2 + 1)
        assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
for row in manifest['entries']:
    assert digest(Path(row['path'])) == (row['bytes'], row['sha256'])
    assert stat.S_IMODE(guarded(Path(row['path'])).stat().st_mode) == row['mode']
if sys.argv[1] == 'publish':
    require_closed(load(E / 'endpoint-locality-retain001/receipt.json'), load(E / 'endpoint-locality-retain001-source-after.json'), {0})
    encoded = gzip.compress(read(stage / 'manifest.json'), compresslevel=9, mtime=0)
    # Exact current unique-inode artifact usage plus publication and closure reserve.
    from run import select_profile, select_allocation
    from runner import GateRunner37
    profile, expected = select_profile(F, 'production-evidence160')
    runner = GateRunner37(profile_path=profile, expected_sha=expected, allocation_path=select_allocation(F, 'phase29'))
    runner.control_paths = (F, R / 'docs/production.md', R / 'scripts/check-boundary.sh', R / 'scripts/tests/test_check_boundary.sh',
                            R / 'crates/behavior-cli/src/lib.rs', R / 'crates/behavior-cli/tests/cli_delivery.rs')
    usage = runner._growth('final')
    assert usage['artifacts'] + manifest['archive_bytes'] + len(encoded) + 262144 <= runner.limits['evidence_bytes'], 'EndpointLocalityRetentionHeadroom'
    out = guarded(E / 'endpoint-locality-pilot-001')
    out.mkdir(mode=0o700, exist_ok=False)
    guarded(out / 'inputs.tar.xz').write_bytes(read(stage / 'inputs.tar.xz'))
    guarded(out / 'manifest.json.gz').write_bytes(encoded)
    assert digest(out / 'inputs.tar.xz') == (manifest['archive_bytes'], manifest['archive_sha256'])
print(json.dumps({'mode': sys.argv[1], 'paths': len(manifest['entries']), 'payloads': len(manifest['members']),
                  'archive_bytes': manifest['archive_bytes'], 'all_payloads_verified': True}))
