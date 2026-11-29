"""Lossless retention/disposal of the closed Native611 and585 compiler caches."""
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
NAME = 'architecture-checkpoint-cache-reclamation-001'
BASE = N / 'bootstrap-runs' / NAME
OUT = P / 'tmp' / NAME
TARGETS = [(P / 'disposable/native-a0610/target', 384 * 1024**2),
           (P / 'disposable/analysis-a0585/target', 128 * 1024**2)]
sys.path.insert(0, str(E))
from artifact_io import RootRegistry, digest, read, write_once
from controller_v2 import artifact_context_for, execution_control_paths, ref_for
from native_accessor_source_canary_v2 import guard_owned_path, _unlinked_parents
from native_partial_cache_retention_v2 import complete_inventory
from native_worker_cache_retention_v2 import archive_groups
from backend_ir_retention_v2 import _archive, _verify_archive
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
        raise ValueError('ArchitectureCheckpointCleanupOwnerFence')
    cursor, seen = os.getpid(), set()
    while cursor > 1 and cursor not in seen:
        if cursor == 2217256:
            raise ValueError('ArchitectureCheckpointCleanupExcludedProcess')
        seen.add(cursor)
        fields = Path('/proc', str(cursor), 'stat').read_text().rsplit(')', 1)[1].split()
        if cursor == fence['controller_pid']:
            if int(fields[19]) != fence['controller_start_ticks']:
                raise ValueError('ArchitectureCheckpointCleanupReusedOwner')
            return fence
        cursor = int(fields[1])
    raise ValueError('ArchitectureCheckpointCleanupNotOwned')


def qualify(refs):
    native_target = P / 'disposable/native-a0610/target'
    analysis_target = P / 'disposable/analysis-a0585/target'
    expected = [
        (N / 'attempts/a0611/checkpoint.json', '363146efeb7355f25723de54a045fde567b8b5ceeb2488ea44f236a95885099b'),
        (N / 'attempts/a0611/child/receipt.json', 'e2e9130976a48332adbd5722c030acdfc6739c75db78f312d572b511a8e5d7ae'),
        (P / 'native-builds/a0611/result.json', '85ed4f3f6d325fbfe8bdc538c873e6e67569aa823c6938bd576e0ceed9165e76'),
        (N / 'attempts/a0585/checkpoint.json', 'a306f12e2ec32e692e47e4ac5700b92152d01a04c05b220dccf8f19fe68f72f6'),
        (N / 'attempts/a0585/child/receipt.json', '8d82bd9daf7062f24914bbd2bc6d2bbf72954c06a555dc2acd494749c895253b'),
        (P / 'native-extraction/a0585/result.json', 'a420e69c4728bc4dfb9f25267c99abc3e3422d1630a7376d5d2637355df227fe'),
    ]
    retained = []
    for path, expected_sha in expected:
        if digest(guarded(path)) != expected_sha:
            raise ValueError('ArchitectureCheckpointCleanupClosedBytes')
        retained.append(ref_for(path, refs))
    subjects = []
    for name, result_path in [('a0611', P / 'native-builds/a0611/result.json'),
                              ('a0585', P / 'native-extraction/a0585/result.json')]:
        attempt = guarded(N / 'attempts' / name)
        RootRegistry({'attempt': attempt}).verify_closed('attempt')
        cp = read(attempt / 'checkpoint.json')
        receipt = read(attempt / 'child/receipt.json', limit=32 * 1024**2)
        result = read(guarded(result_path))
        if (cp['stage_outcome'] != 'succeeded' or cp['source_validation_error'] is not None
                or cp['outcome']['operational'] != 'closed' or receipt['exit_code'] != 0
                or receipt['stop_reason'] is not None or not receipt['tree_empty']
                or not receipt['group_empty'] or receipt['final_storage_inventory_error'] is not None
                or cp['source_subject_ref'] != receipt['source_subject_ref']
                or cp['source_subject_ref'] != result['source_subject_ref']
                or result['native_proof'] != 'unestablished'):
            raise ValueError('ArchitectureCheckpointCleanupUnqualifiedOwner')
        subjects.append(cp['source_subject_ref'])
        if name == 'a0611':
            if (result['target'] != str(native_target) or result['cargo_exit_code'] != 0
                    or any(v != 0 for v in result['development_results'].values())
                    or any(v != 0 for v in result['scoped_quality'].values())
                    or set(result['built_executables']) != {'R', 'GV', 'B', 'oracle'}):
                raise ValueError('ArchitectureCheckpointCleanupNativeResult')
            for executable in result['built_executables'].values():
                path = guarded(executable['path'])
                if not path.is_relative_to(P / 'native-builds/a0611/retained'):
                    raise ValueError('ArchitectureCheckpointCleanupExecutableNotRetained')
                if path.stat().st_size != executable['bytes'] or digest(path) != executable['sha256']:
                    raise ValueError('ArchitectureCheckpointCleanupExecutableChanged')
                retained.append(ref_for(path, refs))
        elif (result['analysis_target'] != str(analysis_target)
                or result['extraction_exit_code'] != 0 or result['translation_exit_code'] != 0):
            raise ValueError('ArchitectureCheckpointCleanupAnalysisResult')
    prior = guarded(N / 'attempts/a0610')
    RootRegistry({'attempt': prior}).verify_closed('attempt')
    cp = read(prior / 'checkpoint.json')
    receipt = read(prior / 'child/receipt.json', limit=32 * 1024**2)
    if (cp['outcome']['operational'] != 'closed' or cp['source_validation_error'] is not None
            or not receipt['tree_empty'] or not receipt['group_empty']):
        raise ValueError('ArchitectureCheckpointCleanupPriorCacheWriter')
    retained += [ref_for(prior / 'checkpoint.json', refs), ref_for(prior / 'child/receipt.json', refs)]
    for reference in subjects:
        subject = refs.read(reference, limit=32 * 1024**2)
        for row in subject['files']:
            logical = row['logical_ref']
            if logical['root_id'] == 'private' and any(
                    logical['path'].startswith(str(target.relative_to(P)) + '/')
                    for target in [native_target, analysis_target]):
                raise ValueError('ArchitectureCheckpointCleanupFrozenInput')
    return retained


def dispose_target(TARGET, OUT, budget, refs):
    retained = qualify(refs)
    fence = owner()
    current = complete_inventory(TARGET, maximum_bytes=2 * 1024**3)
    if current['file_bytes'] > 800 * 1024**2:
        raise ValueError('ArchitectureCheckpointCleanupExpectedCapacity')
    OUT.mkdir(parents=True, exist_ok=False)
    write_once(OUT / 'complete-inventory.json', current)
    retained.append(ref_for(OUT / 'complete-inventory.json', refs))
    parts, archive_bytes = [], 0
    for index, rows in enumerate(archive_groups(current['files'])):
        path = guarded(OUT / f'part-{index:04d}.tar.gz')
        # Per-root archive caps total512MiB; at most one128MiB part can
        # overshoot before rejection. The parent reserves640MiB for both roots.
        _archive(TARGET, rows, path)
        _verify_archive(path, rows)
        reference = ref_for(path, refs)
        archive_bytes += reference['bytes']
        if archive_bytes > budget:
            raise ValueError('ArchitectureCheckpointCleanupArchiveCapacity')
        parts.append({'archive_ref': reference, 'files': rows})
        retained.append(reference)
    write_once(OUT / 'archive-index.json', {'parts': parts, 'archive_bytes': archive_bytes})
    retained.append(ref_for(OUT / 'archive-index.json', refs))
    if complete_inventory(TARGET, maximum_bytes=2 * 1024**3) != current:
        raise ValueError('ArchitectureCheckpointCleanupChangedBeforeDisposal')
    qualify(refs)
    registration = OwnedCleanup(P).register(TARGET, retained_refs=retained, registry=refs)
    write_once(OUT / 'registration.json', registration)
    # Do not use the generic global /proc scanner. The closed predecessor,
    # exclusive tree lease, fixed own-fence ancestry and unchanged bytes bound
    # this finite disposal. Inspect only our own ancestry, never other tasks.
    removed = 0
    for row in current['files']:
        if owner() != fence:
            raise ValueError('ArchitectureCheckpointCleanupOwnerChanged')
        path = guarded(TARGET / row['path'])
        info = path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_size != row['bytes']
                or stat.S_IMODE(info.st_mode) != row['mode'] or digest(path) != row['sha256']):
            raise ValueError('ArchitectureCheckpointCleanupMemberChanged')
        path.unlink()
        removed += 1
        time.sleep(0.002)
        if removed % 8 == 0:
            time.sleep(0.25)
    for row in sorted([r for r in current['directories'] if r['path'] != '.'],
                      key=lambda r: (-len(Path(r['path']).parts), r['path'])):
        if owner() != fence:
            raise ValueError('ArchitectureCheckpointCleanupOwnerChanged')
        path = guarded(TARGET / row['path'])
        if stat.S_IMODE(path.lstat().st_mode) != row['mode']:
            raise ValueError('ArchitectureCheckpointCleanupDirectoryChanged')
        path.rmdir()
        time.sleep(0.01)
    remaining = complete_inventory(TARGET, maximum_bytes=2 * 1024**3)
    if remaining['files'] or len(remaining['directories']) != 1:
        raise ValueError('ArchitectureCheckpointCleanupUnexpectedRemainder')
    for reference in retained:
        refs.verify(reference)
    qualify(refs)
    write_once(OUT / 'result.json', {
        'format': 'core036.architecture-checkpoint-cache-reclamation.v1', 'target': str(TARGET),
        'removed_files': removed, 'removed_unique_inode_bytes': current['unique_inode_bytes'],
        'archive_bytes': archive_bytes, 'all_original_paths_modes_bytes_retained': True,
        'retained_executables_verified': True, 'feature_complete': False,
    })
    return 0


def child():
    refs, _ = artifact_context_for('w001')
    intent = read(guarded(BASE / 'intent.json'))
    for reference in intent['bindings']:
        refs.verify(reference)
    OUT.mkdir(parents=True, exist_ok=False)
    for index, (target, budget) in enumerate(TARGETS):
        dispose_target(target, OUT / f'cache-{index:03d}', budget, refs)
    return 0


def parent():
    refs, store = artifact_context_for('w001')
    if guarded(P / 'active-tree.json').exists():
        raise ValueError('ArchitectureCheckpointCleanupExistingTree')
    qualify(refs)
    baseline = guarded(N / 'attempts/a0611')
    RootRegistry({'attempt': baseline}).verify_closed('attempt')
    receipt = read(baseline / 'child/receipt.json', limit=32 * 1024**2)
    if receipt['exit_code'] != 0 or receipt['stop_reason'] is not None or not receipt['tree_empty'] or not receipt['group_empty']:
        raise ValueError('ArchitectureCheckpointCleanupBaseline')
    profile_path = guarded(F / 'inputs/v2/profiles/native-consumer-capacity-001.json')
    profile = read(profile_path)
    usage = receipt['final_resource_observation']['growth_apparent_unique_inode_bytes']
    if profile['limits']['temporary_bytes'] - usage['temporary'] < 640 * 1024**2:
        raise ValueError('ArchitectureCheckpointCleanupTemporaryHeadroom')
    if profile['limits']['combined_bytes'] - sum(usage.values()) < 256 * 1024**2:
        raise ValueError('ArchitectureCheckpointCleanupCombinedHeadroom')
    sources = [Path(__file__), profile_path, *sorted(E.glob('*.py')), *sorted(E.glob('*.json')),
               N / 'attempts/a0611/checkpoint.json', N / 'attempts/a0611/child/receipt.json',
               P / 'native-builds/a0611/result.json', N / 'attempts/a0585/checkpoint.json',
               N / 'attempts/a0585/child/receipt.json', P / 'native-extraction/a0585/result.json']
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
    write_once(BASE / 'intent.json', {'bindings': bindings, 'targets': [str(target) for target, _ in TARGETS],
        'reason': 'Losslessly retain and reclaim only the exact closed Native611 and585 compiler caches; preserve worker sources, immutable build results, retained executables, proof sources/raw exports, unrelated033 and shared SDK/backend data.'})
    python = read(guarded(E / 'native-environment-inputs-v2.json'))['tools']['python']
    if digest(guarded(python['path'])) != python['sha256']:
        raise ValueError('ArchitectureCheckpointCleanupPython')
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
        raise ValueError('ArchitectureCheckpointCleanupArguments')
    parent()
