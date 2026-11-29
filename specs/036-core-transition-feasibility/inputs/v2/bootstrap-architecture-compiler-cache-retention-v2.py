"""Reclaim the exact retained new directory epoch; preserve prior registration."""
# ruff: noqa: E402

import json
import os
from pathlib import Path
import stat
import sys
import time

sys.dont_write_bytecode = True
STARTED = time.monotonic_ns()
R = Path('/data/repos/behavior-ir-core-033')
E = R / 'experiments/transition-study036'
F = R / 'specs/036-core-transition-feasibility'
P = Path('/var/tmp/behavior-ir-core036-v2/w001')
N = Path('/var/tmp/behavior-ir-core036-evidence-v2/w001')
NAME = 'architecture-checkpoint-compiler-cache-002'
BASE = N / 'bootstrap-runs' / NAME
OUT = N / 'cache-retention' / NAME
ARCHIVE = N / 'cache-retention/architecture-checkpoint-compiler-cache-001'
OLD_REGISTRATION = P / 'cleanup-registry/e06471cd2fb191527ec7e235ac1474c381a9c0889b5525e9a5a3b21373346fda.json'
TARGET = P / 'disposable/native-a0007/target'
sys.path.insert(0, str(E))
from artifact_io import RootRegistry, digest, read, write_once
from controller_v2 import artifact_context_for, execution_control_paths, ref_for
from native_accessor_source_canary_v2 import guard_owned_path, _unlinked_parents
from native_partial_cache_retention_v2 import complete_inventory
from native_worker_cache_retention_v2 import archive_groups
from backend_ir_retention_v2 import _verify_archive
from owned_cleanup import OwnedCleanup
from recorder import V2Runner


def guarded(path):
    path = guard_owned_path(Path(path))
    _unlinked_parents(path)
    return path


def owner():
    fence = read(guarded(P / 'active-tree.json'))
    if (fence['output'] != str(P / 'bootstrap' / NAME)
            or fence['boot_id'] != Path('/proc/sys/kernel/random/boot_id').read_text().strip()):
        raise ValueError('ArchitectureCompilerCacheOwnerFence')
    cursor, seen = os.getpid(), set()
    while cursor > 1 and cursor not in seen:
        if cursor == 2217256:
            raise ValueError('ArchitectureCompilerCacheExcludedProcess')
        seen.add(cursor)
        fields = Path('/proc', str(cursor), 'stat').read_text().rsplit(')', 1)[1].split()
        if cursor == fence['controller_pid']:
            if int(fields[19]) != fence['controller_start_ticks']:
                raise ValueError('ArchitectureCompilerCacheReusedOwner')
            return fence
        cursor = int(fields[1])
    raise ValueError('ArchitectureCompilerCacheNotOwned')


def qualify(refs):
    expected = [
        (N / 'attempts/a0612/checkpoint.json', 'f9f7dfe238e955d95a4854cd42e49d4d14508e23c4ba5ded7557e2219ddc8130'),
        (N / 'attempts/a0612/child/receipt.json', '6e1872c65bfdf8813482a0ed39c4226261e191c6892d690bc22baa77ca0e8a66'),
        (P / 'native-builds/a0612/result.json', '0c4f0baa8bd7a00ecd6ccf8c43ea4f89b5d1aee8dbca5d47dcc555092d41cb89'),
        (N / 'attempts/a0613/checkpoint.json', 'b3435d8e51d4aca7f34a8433ae49ec591eb682d74a1d4b3b9db3c024cd748eaa'),
        (N / 'attempts/a0613/child/receipt.json', 'd3554a4d7fe103689193b0021b1a5d9ca5acf39e51d488ae239edef05dccef13'),
        (P / 'native-builds/a0613/result.json', '2a89d5ccd851658bab1d7c38fd4158315b108faf895207075e81ad6ab293145c'),
    ]
    retained = []
    for path, expected_sha in expected:
        if digest(guarded(path)) != expected_sha:
            raise ValueError('ArchitectureCompilerCacheClosedBytes')
        retained.append(ref_for(path, refs))
    for name in ['a0612', 'a0613']:
        attempt = guarded(N / 'attempts' / name)
        RootRegistry({'attempt': attempt}).verify_closed('attempt')
        cp = read(attempt / 'checkpoint.json')
        receipt = read(attempt / 'child/receipt.json', limit=32 * 1024**2)
        result = read(guarded(P / 'native-builds' / name / 'result.json'))
        if (cp['source_validation_error'] is not None or cp['outcome']['operational'] != 'closed'
                or receipt['stop_reason'] is not None or not receipt['tree_empty']
                or not receipt['group_empty'] or receipt['final_storage_inventory_error'] is not None
                or receipt['final_incremental_storage_bytes']
                != receipt['final_resource_observation']['growth_apparent_unique_inode_bytes']
                or cp['source_subject_ref'] != receipt['source_subject_ref']
                or cp['source_subject_ref'] != result['source_subject_ref']
                or result['cargo_exit_code'] != 0 or result['target'] != str(TARGET)
                or result['native_proof'] != 'unestablished'):
            raise ValueError('ArchitectureCompilerCacheUnqualifiedWriter')
        if name == 'a0612':
            if (cp['stage_outcome'] != 'succeeded' or receipt['exit_code'] != 0
                    or any(v != 0 for v in result['development_results'].values())
                    or any(v != 0 for v in result['scoped_quality'].values())
                    or set(result['built_executables']) != {'R', 'GV', 'B', 'oracle'}):
                raise ValueError('ArchitectureCompilerCachePositiveWriter')
            for executable in result['built_executables'].values():
                path = guarded(executable['path'])
                if (not path.is_relative_to(P / 'native-builds/a0612/retained')
                        or path.stat().st_size != executable['bytes']
                        or digest(path) != executable['sha256']):
                    raise ValueError('ArchitectureCompilerCacheRetainedExecutable')
                retained.append(ref_for(path, refs))
            subject = refs.read(cp['source_subject_ref'], limit=32 * 1024**2)
            matches = [row for row in subject['files'] if row['logical_ref']['root_id'] == 'future_evidence'
                       and row['logical_ref']['path'] == 'architecture-checkpoint-001/new-empty-engineering-cache.json']
            if len(matches) != 1:
                raise ValueError('ArchitectureCompilerCacheNewEpochBinding')
            refs.verify(matches[0]['logical_ref'])
            refs.verify(matches[0]['snapshot_ref'])
        else:
            if (cp['stage_outcome'] != 'failed' or receipt['exit_code'] != 1
                    or result['development_results'] != {'view-refinement': 101, 'canonical-fold-refinement': 0}
                    or any(v != 0 for v in result['scoped_quality'].values())):
                raise ValueError('ArchitectureCompilerCacheExpectedNegativeWriter')
            failed = guarded(P / 'native-builds/a0613/view-refinement/stdout.txt').read_text()
            if ('CompleteOriginalObservationMismatch' not in failed
                    or 'test result: FAILED. 3 passed; 1 failed;' not in failed):
                raise ValueError('ArchitectureCompilerCacheActualSemanticRejection')
        subject = refs.read(cp['source_subject_ref'], limit=32 * 1024**2)
        for row in subject['files']:
            logical = row['logical_ref']
            if logical['root_id'] == 'private' and logical['path'].startswith('disposable/native-a0007/target/'):
                raise ValueError('ArchitectureCompilerCacheFrozenInput')
    current_kernel = guarded(E / 'src/views/kernel.rs')
    if digest(current_kernel) != '0688ea44c429136e93b0d32203f8b32cfda8bc3f116487add20764a6657ce7dd':
        raise ValueError('ArchitectureCompilerCachePassingSourceNotRestored')
    return retained


def child():
    refs, _ = artifact_context_for('w001')
    intent = read(guarded(BASE / 'intent.json'))
    for reference in intent['bindings']:
        refs.verify(reference)
    retained = qualify(refs)
    fence = owner()
    current = read(guarded(ARCHIVE / 'complete-inventory.json'))
    index = read(guarded(ARCHIVE / 'archive-index.json'))
    precount = read(guarded(ARCHIVE / 'archive-precount.json'))
    if complete_inventory(TARGET, maximum_bytes=2 * 1024**3) != current:
        raise ValueError('ArchitectureCompilerCacheChangedAfterRetainedFailure')
    expected_groups = archive_groups(current['files'])
    if len(index['parts']) != len(expected_groups) or len(precount['parts']) != len(expected_groups):
        raise ValueError('ArchitectureCompilerCacheRetainedPartCount')
    total = 0
    for part, rows, counted in zip(index['parts'], expected_groups, precount['parts']):
        if part['files'] != rows or part['archive_ref']['bytes'] != counted['bytes'] or part['archive_ref']['sha256'] != counted['sha256']:
            raise ValueError('ArchitectureCompilerCacheRetainedPartMetadata')
        path = guarded(refs.verify(part['archive_ref']))
        if not path.is_relative_to(ARCHIVE):
            raise ValueError('ArchitectureCompilerCacheRetainedPartScope')
        _verify_archive(path, rows)
        total += part['archive_ref']['bytes']
        retained.append(part['archive_ref'])
    if total != index['archive_bytes'] or total != precount['total']:
        raise ValueError('ArchitectureCompilerCacheRetainedTotal')
    for name in ['complete-inventory.json', 'archive-index.json', 'archive-precount.json']:
        retained.append(ref_for(guarded(ARCHIVE / name), refs))
    old = read(guarded(OLD_REGISTRATION))
    if digest(OLD_REGISTRATION) != '3b2e1842e0ec333570d6c1eb8ee2e3b68c084827abc901541695042aa219d220' or old['target'] != str(TARGET):
        raise ValueError('ArchitectureCompilerCacheOldRegistration')
    retained.append(ref_for(OLD_REGISTRATION, refs))
    # Preserve the old path-only registration. This is a different, explicitly
    # created directory epoch: source-bound empty creation + closed612/613 writers.
    OwnedCleanup(P)._target(TARGET)
    info = TARGET.stat()
    if (info.st_dev, info.st_ino) == (old['device'], old['inode']) or info.st_uid != os.geteuid():
        raise ValueError('ArchitectureCompilerCacheDirectoryEpoch')
    OUT.mkdir(parents=True, exist_ok=False)
    record = {
        'format': 'core036.cleanup-registration.directory-epoch.v1',
        'target': str(TARGET), 'device': info.st_dev, 'inode': info.st_ino,
        'epoch_creation_ref': ref_for(guarded(N / 'architecture-checkpoint-001/new-empty-engineering-cache.json'), refs),
        'preserved_prior_registration_ref': ref_for(OLD_REGISTRATION, refs),
        'retained_refs': retained,
        'closed_writers': ['a0612', 'a0613'],
        'scope': 'Only this newly created owned directory epoch; no replacement, relocation or rebinding of the old registration'}
    registration = guarded(P / 'cleanup-registry-epochs' / OLD_REGISTRATION.stem / (NAME + '.json'))
    write_once(registration, record)
    if read(registration) != record:
        raise ValueError('ArchitectureCompilerCacheEpochRegistrationReadback')
    write_once(OUT / 'registration-ref.json', ref_for(registration, refs))
    qualify(refs)
    if complete_inventory(TARGET, maximum_bytes=2 * 1024**3) != current:
        raise ValueError('ArchitectureCompilerCacheChangedBeforeDisposal')
    removed = 0
    def same_epoch():
        current_info = TARGET.stat()
        if owner() != fence or (current_info.st_dev, current_info.st_ino) != (record['device'], record['inode']):
            raise ValueError('ArchitectureCompilerCacheOwnerOrEpochChanged')
    for row in current['files']:
        same_epoch()
        path = guarded(TARGET / row['path'])
        item = path.lstat()
        if (not stat.S_ISREG(item.st_mode) or item.st_size != row['bytes']
                or stat.S_IMODE(item.st_mode) != row['mode'] or digest(path) != row['sha256']):
            raise ValueError('ArchitectureCompilerCacheMemberChanged')
        path.unlink()
        removed += 1
        time.sleep(0.002)
        if removed % 8 == 0:
            time.sleep(0.25)
    for row in sorted([r for r in current['directories'] if r['path'] != '.'],
                      key=lambda r: (-len(Path(r['path']).parts), r['path'])):
        same_epoch()
        path = guarded(TARGET / row['path'])
        if stat.S_IMODE(path.lstat().st_mode) != row['mode']:
            raise ValueError('ArchitectureCompilerCacheDirectoryChanged')
        path.rmdir()
        time.sleep(0.01)
    remaining = complete_inventory(TARGET, maximum_bytes=2 * 1024**3)
    if remaining['files'] or len(remaining['directories']) != 1:
        raise ValueError('ArchitectureCompilerCacheUnexpectedRemainder')
    for reference in retained:
        refs.verify(reference)
    qualify(refs)
    if read(registration) != record or digest(OLD_REGISTRATION) != '3b2e1842e0ec333570d6c1eb8ee2e3b68c084827abc901541695042aa219d220':
        raise ValueError('ArchitectureCompilerCacheRegistrationChanged')
    write_once(OUT / 'result.json', {
        'format': 'core036.architecture-compiler-cache-retention.v2',
        'target': str(TARGET), 'removed_files': removed,
        'removed_unique_inode_bytes': current['unique_inode_bytes'],
        'existing_verified_archive_bytes': total,
        'all_original_paths_modes_bytes_retained': True,
        'prior_registration_preserved': True,
        'directory_epoch_registration_ref': ref_for(registration, refs),
        'retained_positive_executables_verified': True, 'feature_complete': False})
    return 0


def parent():
    refs, store = artifact_context_for('w001')
    if guarded(P / 'active-tree.json').exists():
        raise ValueError('ArchitectureCompilerCacheExistingTree')
    qualify(refs)
    baseline = guarded(P / 'bootstrap/architecture-checkpoint-compiler-cache-001')
    receipt = read(baseline / 'receipt.json', limit=32 * 1024**2)
    if receipt['exit_code'] != 1 or receipt['stop_reason'] is not None or not receipt['tree_empty'] or not receipt['group_empty']:
        raise ValueError('ArchitectureCompilerCacheBaseline')
    profile_path = guarded(F / 'inputs/v2/profiles/native-consumer-capacity-001.json')
    profile = read(profile_path)
    usage = receipt['final_resource_observation']['growth_apparent_unique_inode_bytes']
    if profile['limits']['evidence_bytes'] - usage['artifacts'] < 32 * 1024**2:
        raise ValueError('ArchitectureCompilerCacheEpochMetadataHeadroom')
    sources = [Path(__file__), profile_path, *sorted(E.glob('*.py')), *sorted(E.glob('*.json')),
               N / 'attempts/a0612/checkpoint.json', N / 'attempts/a0612/child/receipt.json',
               P / 'native-builds/a0612/result.json', N / 'attempts/a0613/checkpoint.json',
               N / 'attempts/a0613/child/receipt.json', P / 'native-builds/a0613/result.json',
               N / 'architecture-checkpoint-001/new-empty-engineering-cache.json', E / 'src/views/kernel.rs',
               ARCHIVE / 'complete-inventory.json', ARCHIVE / 'archive-index.json', ARCHIVE / 'archive-precount.json',
               OLD_REGISTRATION, baseline / 'receipt.json',
               N / 'bootstrap-runs/architecture-checkpoint-compiler-cache-001/result.json']
    bindings = [ref_for(guarded(path), refs) for path in sources]
    BASE.mkdir(parents=True, exist_ok=False)
    from frozen_source_reuse_v2 import FrozenSourceWriter
    anchors = FrozenSourceWriter(refs, 'w001', root_id='future_evidence').anchors
    rows = []
    for reference in bindings:
        snapshot = anchors.get((reference['bytes'], reference['sha256']))
        if snapshot is None:
            saved = BASE / 'sources' / reference['sha256']
            if not saved.exists():
                write_once(saved, refs.verify(reference).read_bytes())
            snapshot = ref_for(saved, refs)
        refs.verify(snapshot)
        rows.append({'logical_ref': reference, 'snapshot_ref': snapshot})
    write_once(BASE / 'source-index.json', {'format': 'core036.cache-maintenance-source.v1', 'files': rows})
    write_once(BASE / 'intent.json', {'bindings': bindings, 'target': str(TARGET), 'retained_archive': str(ARCHIVE),
        'reason': 'Losslessly retain the current exact compiler cache after closed positive612 and expected semantic mutant613; preserve retained positive612 executables separately and do not attribute current mutable test binaries to earlier generations; preserve worker sources, immutable build results, retained executables, proof sources/raw exports, unrelated033 and shared SDK/backend data.'})
    python = read(guarded(E / 'native-environment-inputs-v2.json'))['tools']['python']
    if digest(guarded(python['path'])) != python['sha256']:
        raise ValueError('ArchitectureCompilerCachePython')
    argv = [python['path'], str(Path(__file__)), '--child']
    source_ref = ref_for(BASE / 'source-index.json', refs)
    write_once(BASE / 'declaration.json', {'stage': 'NATIVE', 'profile': profile, 'argv': argv,
        'wall_seconds': 1800, 'start_monotonic_ns': STARTED, 'source_subject_ref': source_ref,
        'scope': 'lossless closed compiler cache reclamation; no scientific acceptance'})
    runner = V2Runner(profile, started_ns=STARTED,
        control_paths=[*execution_control_paths(), N], artifact_store=store)
    receipt = runner.run(argv, P / 'bootstrap' / NAME, wall_seconds=1800,
        child_kind='extended', source_subject_ref=source_ref,
        env={'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONPATH': str(E)})
    for reference in bindings:
        refs.verify(reference)
    write_once(BASE / 'result.json', {'receipt_ref': ref_for(P / 'bootstrap' / NAME / 'receipt.json', refs),
        'actual_exit': receipt['exit_code'], 'stop_reason': receipt['stop_reason'],
        'tree_empty': receipt['tree_empty'], 'group_empty': receipt['group_empty'],
        'all_source_bytes_equal_after': True, 'feature_complete': False})
    print(json.dumps({k: receipt[k] for k in ['exit_code', 'stop_reason', 'tree_empty', 'group_empty',
        'final_storage_inventory_error', 'final_resource_observation']}))
    print(guarded(P / 'bootstrap' / NAME / 'stderr.txt').read_text()[-2500:])


if __name__ == '__main__':
    if sys.argv[1:] == ['--child']:
        raise SystemExit(child())
    if len(sys.argv) != 1:
        raise ValueError('ArchitectureCompilerCacheArguments')
    parent()
