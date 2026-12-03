"""Complete owned065 evidence, with lossless standard gzip-plan reconstruction."""
import gzip
import copy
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
from runner import read, guarded as checked_path
from phase_profile_logic import require_closed
from source_manifest import verify as verify_sources

def guarded(path):
    path = Path(path)
    if any(part in {'parameters.bin', 'compression_prover_key.bin', 'core.mir'} for part in path.parts):
        raise ValueError('ProtectedRetentionPath')
    return checked_path(path)

sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(guarded(path)))
S = guarded(P / 'shared-record-retention065002')

def digest(path):
    path = guarded(path)
    size = path.stat().st_size
    assert size <= 512 * 1024**2
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(65536), b''):
            h.update(block)
    return size, h.hexdigest()

def walk(path):
    path = guarded(path)
    info = path.lstat()
    assert not stat.S_ISLNK(info.st_mode)
    if stat.S_ISDIR(info.st_mode):
        for child in sorted(path.iterdir()):
            yield from walk(guarded(child))
    else:
        assert stat.S_ISREG(info.st_mode)
        yield path

def decoded(raw):
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
        result = stream.read(32 * 1024**2 + 1)
    assert len(result) <= 32 * 1024**2
    return result

def validate(stage, manifest):
    archive = guarded(stage / 'inputs.tar.xz')
    assert digest(archive) == (manifest['archive_bytes'], manifest['archive_sha256'])
    expected = manifest['members']
    indexed = {row['name']: row for row in expected}
    assert len(indexed) == len(expected)
    assert set(indexed) == {row['archive_member'] for row in manifest['entries']}
    assert len({row['path'] for row in manifest['entries']}) == len(manifest['entries'])
    aliases = load(E / 'shared-record-import-aliases065001.json')
    archived = {row['path']: row for row in manifest['entries']}
    for row in aliases['cases']:
        assert archived[row['plan']]['sha256'] == row['plan_sha256']
        assert archived[row['plan']]['transport'] == 'gzip.compress-level1-mtime0'
    with tarfile.open(archive, 'r:xz') as tar:
        assert tar.getnames() == [row['name'] for row in expected]
        for row in expected:
            with tar.extractfile(row['name']) as stream:
                h = hashlib.sha256(); size = 0
                for block in iter(lambda: stream.read(65536), b''):
                    h.update(block); size += len(block)
            assert (size, h.hexdigest()) == (row['bytes'], row['sha256'])
        for row in manifest['entries']:
            if row.get('transport') == 'gzip.compress-level1-mtime0':
                with tar.extractfile(row['archive_member']) as stream:
                    raw = stream.read(32 * 1024**2 + 1)
                assert len(raw) <= 32 * 1024**2
                restored = gzip.compress(raw, compresslevel=1, mtime=0)
                assert (len(restored), sha(restored)) == (row['bytes'], row['sha256'])
            else:
                member = indexed[row['archive_member']]
                assert (member['bytes'], member['sha256']) == (row['bytes'], row['sha256'])
    for row in manifest['entries']:
        path = guarded(row['path'])
        assert digest(path) == (row['bytes'], row['sha256'])
        assert stat.S_IMODE(path.stat().st_mode) == row['mode']

def main():
    mode = sys.argv[1]
    assert mode in ['pack', 'check', 'controls', 'publish']
    quality = load(E / 'current-native-quality-018.json')
    verify_sources(R, E, quality['files_manifest'])
    if mode == 'pack':
        S.mkdir(mode=0o700, exist_ok=False)
        guarded(S / 'controller.py').write_bytes(read(Path(__file__)))
        paths = {S / 'controller.py'}
        scope = str(F.relative_to(R))
        for args in [['diff', '--name-only', 'HEAD', '--', scope], ['ls-files', '--others', '--exclude-standard', '--', scope]]:
            for name in subprocess.check_output(['git', *args], cwd=R, text=True).splitlines():
                path = guarded(R / name)
                active_output = guarded(load(P / 'active-tree.json')['output'])
                assert active_output.is_relative_to(E)
                if path.exists() and not path.is_relative_to(active_output):
                    paths.add(path)
        for root in ['shared-record-source065001', 'shared-record-import-aliases065001',
                     'shared-record-endpoint-source065001', 'shared-record-allocation-source065001',
                     'shared-record-coverage-source065001', 'allocation-phase39-source001',
                     'allocation-phase39-small-red001', 'shared-record-archive-source065001', 'shared-record-retain-source065003', 'cache-library-preservation-shared065red001',
                     'checker-dedup-shared065old1', 'checker-dedup-shared065more1',
                     'endpoint-projects/endpoint065owner', 'shared-record-endpoint065001',
                     'acceptance-allocation065001', 'tmp/shared-record065-candidate-n256-h8',
                     'tmp/acceptance-allocation065001']:
            paths.update(walk(P / root))
        paths.update([guarded(P / 'shared-record-retention065001/controller.py'), guarded(P / 'shared-record-retention065001/manifest.json')])
        paths.update(walk(P / 'shared-record-retain-source065002'))
        for rel in quality['native_input_changes_since_previous'] + quality['native_inputs_added_since_previous']:
            paths.add(guarded(R / rel))
        closures = []
        for path in sorted(paths):
            if path.name != 'receipt.json' or not path.is_relative_to(E):
                continue
            run = path.parent.name
            receipt = load(path); after = load(E / (run + '-source-after.json'))
            if run in ['canonical-042', 'canonical-043']:
                assert receipt['exit_code'] == -9 and receipt['stop_reason'] == 'CacheGrowthLimit'
                assert receipt['tree_empty'] and receipt['group_empty'] and not receipt['leftovers_killed'] and after['source_unchanged']
            else:
                codes = {101} if run in ['shared-record-work-red001', 'shared-record-work-green001'] else {1} if run == 'shared-record-retain-controls001' else {0}
                require_closed(receipt, after, codes)
            subject = load(E / (run + '-subject.json'))
            paths.add(guarded(E / subject['files_manifest']['path']))
            closures.append(dict(run=run, exit_code=receipt['exit_code'], stop_reason=receipt['stop_reason'],
                                 receipt_sha256=sha(read(path)), source_after_sha256=sha(read(E / (run + '-source-after.json')))))
        aliases = load(E / 'shared-record-import-aliases065001.json')
        plans = {guarded(row['plan']): row['plan_sha256'] for row in aliases['cases']}
        assert len(plans) == 86 and all(sha(read(path)) == checksum for path, checksum in plans.items())
        entries = []; payloads = {}; members = []
        archive = guarded(S / 'inputs.tar.xz')
        with tarfile.open(archive, 'w:xz', preset=8) as tar:
            for path in sorted(paths):
                size, checksum = digest(path)
                info = path.stat()
                row = dict(path=str(path), bytes=size, sha256=checksum, mode=stat.S_IMODE(info.st_mode))
                payload = None
                if path in plans:
                    payload = decoded(read(path))
                    assert gzip.compress(payload, compresslevel=1, mtime=0) == read(path)
                    row['transport'] = 'gzip.compress-level1-mtime0'
                    encoded_checksum = sha(payload)
                else:
                    encoded_checksum = checksum
                member = encoded_checksum + '.payload'
                row['archive_member'] = member; entries.append(row)
                if member in payloads:
                    continue
                payloads[member] = True
                item = tarfile.TarInfo(member); item.mode = 0o600; item.mtime = 0
                item.size = len(payload) if payload is not None else size
                if payload is not None:
                    tar.addfile(item, io.BytesIO(payload))
                else:
                    with path.open('rb') as stream:
                        tar.addfile(item, stream)
                members.append(dict(name=member, bytes=item.size, sha256=encoded_checksum))
        with archive.open('rb') as stream:
            os.fsync(stream.fileno())
        size, checksum = digest(archive)
        manifest = dict(format='core038.shared-record-retention.v1', entries=entries, members=members,
                        archive_bytes=size, archive_sha256=checksum, closures=closures,
                        native_source_manifest=quality['files_manifest'], source_git_parent='b955dfa5965df05564ac590c200963b10935d341',
                        baseline_archive_reuse=dict(git_commit='064e6548ba8cc90ca2b6c7b3d9b2840bcb3af11e',
                            path=str((E / 'value-normalization-pilot-001/inputs.tar.xz').relative_to(R)),
                            sha256='4a134f58514e4e4d57fa223958d952300187d5d5e09ceaa2ee3137e38f1d264c'),
                        gzip_plan_count=len(plans), controller_sha256=sha(read(Path(__file__))),
                        restoration='Recreate original owned directories, restore each complete tar payload to its indexed path and mode. For the86 explicitly marked gzip plans, use the pinned Python gzip.compress(payload,compresslevel=1,mtime=0); every reconstructed original container byte count/SHA is checked. Verify all restored complete identities before raw-only consumers. Each plan retains its full per-path canonical-tree/owner/mode/timestamp restoration instructions. Baseline051 complete source/executable archive reuse is explicit; other source inputs are in the reachable Git parent and source manifests.',
                        whole_product_complete=False)
        guarded(S / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    else:
        manifest = load(S / 'manifest.json')
        assert manifest['controller_sha256'] == sha(read(Path(__file__)))
    validate(S, manifest)
    if mode == 'controls':
        for field in ['omission', 'corruption']:
            changed = copy.deepcopy(manifest)
            if field == 'omission':
                changed['members'].pop()
            else:
                changed['members'][0]['sha256'] = '0' * 64
            try:
                validate(S, changed)
            except AssertionError:
                pass
            else:
                raise AssertionError('RetentionControlEscaped:' + field)
    if mode == 'publish':
        require_closed(load(E / 'shared-record-retain-pack002/receipt.json'), load(E / 'shared-record-retain-pack002-source-after.json'), {0})
        reserve = load(F / 'inputs/profile-data-reserve3824.json')['limits']['data_admission_bytes']
        free = os.statvfs(R)
        if free.f_bavail * free.f_frsize < reserve + 2 * manifest['archive_bytes'] + 2 * 1024**2:
            raise ValueError('PublicationCopyAndGitReserve')
        target = guarded(E / 'shared-record-pilot-065'); target.mkdir(exist_ok=True)
        assert not guarded(target / 'inputs.tar.xz').exists() and not guarded(target / 'manifest.json.gz').exists()
        for name in ['inputs.tar.xz', 'controller.py']:
            data = read(S / name)
            with guarded(target / name).open('xb') as stream:
                stream.write(data); stream.flush(); os.fsync(stream.fileno())
        encoded = gzip.compress(read(S / 'manifest.json'), compresslevel=9, mtime=0)
        assert decoded(encoded) == read(S / 'manifest.json')
        guarded(target / 'manifest.json.gz').write_bytes(encoded)
        validate(target, manifest)
    print(json.dumps(dict(mode=mode, entries=len(manifest['entries']), members=len(manifest['members']),
                         archive_bytes=manifest['archive_bytes'], exact_gzip_plans=manifest['gzip_plan_count'], whole_product_complete=False)))

if __name__ == '__main__':
    main()
