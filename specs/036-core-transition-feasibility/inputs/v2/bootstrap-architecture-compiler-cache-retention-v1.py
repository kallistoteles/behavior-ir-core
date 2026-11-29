"""Lossless current compiler-cache retention after closed612/613 writers."""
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
NAME = 'architecture-checkpoint-compiler-cache-001'
BASE = N / 'bootstrap-runs' / NAME
OUT = N / 'cache-retention' / NAME
TARGET = P / 'disposable/native-a0007/target'
sys.path.insert(0, str(E))
from artifact_io import RootRegistry, digest, read, write_once
from controller_v2 import artifact_context_for, execution_control_paths, ref_for
from native_accessor_source_canary_v2 import guard_owned_path, _unlinked_parents
from native_partial_cache_retention_v2 import complete_inventory
from native_worker_cache_retention_v2 import archive_groups
from backend_ir_retention_v2 import _archive, _archive_stream, _verify_archive
from native_canary_cache_retention_v2 import CountOnlySink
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
    current = complete_inventory(TARGET, maximum_bytes=2 * 1024**3)
    if current['file_bytes'] > 1280 * 1024**2:
        raise ValueError('ArchitectureCompilerCacheExpectedCapacity')
    OUT.mkdir(parents=True, exist_ok=False)
    write_once(OUT / 'complete-inventory.json', current)
    retained.append(ref_for(OUT / 'complete-inventory.json', refs))
    # Count/hash the exact deterministic archives before allocating any archive.
    groups = archive_groups(current['files'])
    projected = []
    for rows in groups:
        sink = CountOnlySink()
        _archive_stream(TARGET, rows, sink, compressed_limit=128 * 1024**2)
        projected.append({'bytes': sink.total, 'sha256': sink.checksum.hexdigest()})
    budget = intent['archive_byte_budget']
    if sum(row['bytes'] for row in projected) > budget:
        raise ValueError('ArchitectureCompilerCacheProjectedArtifactCapacity')
    write_once(OUT / 'archive-precount.json', {'parts': projected, 'total': sum(row['bytes'] for row in projected)})
    retained.append(ref_for(OUT / 'archive-precount.json', refs))
    parts, archive_bytes = [], 0
    for index, rows in enumerate(groups):
        path = guarded(OUT / f'part-{index:04d}.tar.gz')
        # Exact precount is checked before archival; never increase a reader bound.
        _archive(TARGET, rows, path)
        _verify_archive(path, rows)
        reference = ref_for(path, refs)
        archive_bytes += reference['bytes']
        if reference['bytes'] != projected[index]['bytes'] or reference['sha256'] != projected[index]['sha256']:
            raise ValueError('ArchitectureCompilerCacheArchivePrecountChanged')
        if archive_bytes > budget:
            raise ValueError('ArchitectureCompilerCacheArchiveCapacity')
        parts.append({'archive_ref': reference, 'files': rows})
        retained.append(reference)
    write_once(OUT / 'archive-index.json', {'parts': parts, 'archive_bytes': archive_bytes})
    retained.append(ref_for(OUT / 'archive-index.json', refs))
    if complete_inventory(TARGET, maximum_bytes=2 * 1024**3) != current:
        raise ValueError('ArchitectureCompilerCacheChangedBeforeDisposal')
    qualify(refs)
    registration = OwnedCleanup(P).register(TARGET, retained_refs=retained, registry=refs)
    write_once(OUT / 'registration.json', registration)
    # Do not use the generic global /proc scanner. The closed predecessor,
    # exclusive tree lease, fixed own-fence ancestry and unchanged bytes bound
    # this finite disposal. Inspect only our own ancestry, never other tasks.
    removed = 0
    for row in current['files']:
        if owner() != fence:
            raise ValueError('ArchitectureCompilerCacheOwnerChanged')
        path = guarded(TARGET / row['path'])
        info = path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_size != row['bytes']
                or stat.S_IMODE(info.st_mode) != row['mode'] or digest(path) != row['sha256']):
            raise ValueError('ArchitectureCompilerCacheMemberChanged')
        path.unlink()
        removed += 1
        time.sleep(0.002)
        if removed % 8 == 0:
            time.sleep(0.25)
    for row in sorted([r for r in current['directories'] if r['path'] != '.'],
                      key=lambda r: (-len(Path(r['path']).parts), r['path'])):
        if owner() != fence:
            raise ValueError('ArchitectureCompilerCacheOwnerChanged')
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
    write_once(OUT / 'result.json', {
        'format': 'core036.architecture-compiler-cache-retention.v1', 'target': str(TARGET),
        'removed_files': removed, 'removed_unique_inode_bytes': current['unique_inode_bytes'],
        'archive_bytes': archive_bytes, 'all_original_paths_modes_bytes_retained': True,
        'retained_executables_verified': True, 'feature_complete': False,
    })
    return 0


def parent():
    refs, store = artifact_context_for('w001')
    if guarded(P / 'active-tree.json').exists():
        raise ValueError('ArchitectureCompilerCacheExistingTree')
    qualify(refs)
    baseline = guarded(N / 'attempts/a0613')
    RootRegistry({'attempt': baseline}).verify_closed('attempt')
    receipt = read(baseline / 'child/receipt.json', limit=32 * 1024**2)
    if receipt['exit_code'] != 1 or receipt['stop_reason'] is not None or not receipt['tree_empty'] or not receipt['group_empty']:
        raise ValueError('ArchitectureCompilerCacheBaseline')
    profile_path = guarded(F / 'inputs/v2/profiles/native-consumer-capacity-001.json')
    profile = read(profile_path)
    usage = receipt['final_resource_observation']['growth_apparent_unique_inode_bytes']
    archive_budget = min(512 * 1024**2, profile['limits']['evidence_bytes'] - usage['artifacts'] - 64 * 1024**2)
    if archive_budget < 64 * 1024**2:
        raise ValueError('ArchitectureCompilerCacheArtifactHeadroom')
    if profile['limits']['combined_bytes'] - sum(usage.values()) < archive_budget:
        raise ValueError('ArchitectureCompilerCacheCombinedHeadroom')
    sources = [Path(__file__), profile_path, *sorted(E.glob('*.py')), *sorted(E.glob('*.json')),
               N / 'attempts/a0612/checkpoint.json', N / 'attempts/a0612/child/receipt.json',
               P / 'native-builds/a0612/result.json', N / 'attempts/a0613/checkpoint.json',
               N / 'attempts/a0613/child/receipt.json', P / 'native-builds/a0613/result.json',
               N / 'architecture-checkpoint-001/new-empty-engineering-cache.json', E / 'src/views/kernel.rs']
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
    write_once(BASE / 'intent.json', {'bindings': bindings, 'target': str(TARGET), 'archive_byte_budget': archive_budget,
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
