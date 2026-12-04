"""Owned metadata-only Git publication; never refresh historical worktree paths."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from guarded_inventory076 import walk_regular_files as walk
from retention_io068 import sync_retained
from source_manifest import verify

G = '/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git'
ALT = P / 'shared-record-publication-index065001/index'
BRANCH = 'refs/heads/research/038-core-production-readiness-20261129'
PREFIX = str(F.relative_to(R))
NATIVE = {'crates/behavior-core/src/canonical.rs', 'crates/behavior-core/src/invocation.rs', 'crates/behavior-core/src/invocation/replay.rs', 'crates/behavior-core/src/record.rs', 'crates/behavior-store/src/store.rs'}
FLOOR = 4009754624
INDEX_LIMIT = 40 * 1024**2
sha = lambda raw: hashlib.sha256(raw).hexdigest()


def owned(name):
    return name.startswith(PREFIX + '/') or name in NATIVE


def git(args, data=None, alternate=False, index_path=None):
    env = dict(os.environ)
    if index_path is not None:
        assert not alternate
        env['GIT_INDEX_FILE'] = str(guarded(index_path))
    elif alternate:
        env['GIT_INDEX_FILE'] = str(ALT)
    command = [G, '-c', 'gc.auto=0', '-c', 'core.looseCompression=1', '-c', 'maintenance.auto=false', '-c', 'core.preloadindex=false',
        '-c', 'index.threads=1', '-c', 'pack.threads=1', *args]
    child = subprocess.run(command, cwd=R, env=env, input=data, capture_output=True, timeout=120)
    if child.returncode:
        raise RuntimeError(child.stderr.decode())
    return child.stdout


def nonowned(index_path=None):
    raw = git(['ls-files', '--stage', '-z'], index_path=index_path)
    assert len(raw) <= INDEX_LIMIT
    rows = [row for row in raw.split(b'\0') if row and not owned(row.split(b'\t', 1)[1].decode())]
    return dict(count=len(rows), sha256=sha(b'\0'.join(rows)))


def index_digest(path):
    path = guarded(path)
    assert path.stat().st_size <= INDEX_LIMIT
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(65536), b''):
            h.update(block)
    return h.hexdigest()


def tree_rows(base):
    rows = {}
    for raw in git(['ls-tree', '-r', '-z', '--full-tree', base, '--', PREFIX, *sorted(NATIVE)]).split(b'\0'):
        if raw:
            header, name = raw.split(b'\t', 1)
            mode, kind, blob = header.decode().split()
            assert kind == 'blob' and owned(name.decode())
            rows[name.decode()] = (mode, blob)
    return rows


def main():
    mode, name = sys.argv[1:3]
    assert mode in ['prepare', 'stage', 'commit', 'push'] and name in ['001', '002', '003', '004']
    assert not guarded(P / 'active-tree.json').exists()
    quality = json.loads(read(F / 'evidence/current-native-quality-021.json'))
    verify(R, F / 'evidence', quality['files_manifest'])
    work = guarded(P / ('record-publication-index076' + name))
    if mode == 'prepare':
        work.mkdir(mode=0o700, exist_ok=False)
        base = git(['rev-parse', 'HEAD']).decode().strip()
        expected = '5809d079702e6dbd8d11cda5aa33d6df078b6828'
        assert base == expected and git(['symbolic-ref', 'HEAD']).decode().strip() == BRANCH
        staged = git(['diff', '--cached', '--name-only', '-z', base], alternate=True).decode().split('\0')
        if any(staged):
            previous = json.loads(read(P / 'record-publication-index076003/plan.json'))
            assert previous['base'] == base
            assert {p for p in staged if p} == {row['path'] for row in previous['updates']}
            expected_rows = tree_rows(base)
            for row in previous['updates']:
                if row['mode'] == '0': expected_rows.pop(row['path'], None)
                else: expected_rows[row['path']] = (row['mode'], row['blob'])
            actual_rows = {}
            for row in git(['ls-files', '--stage', '-z', '--', PREFIX, *sorted(NATIVE)], alternate=True).split(b'\0'):
                if not row: continue
                header, path = row.split(b'\t', 1)
                mode_bits, blob, stage_number = header.decode().split()
                assert stage_number == '0'
                actual_rows[path.decode()] = (mode_bits, blob)
            assert actual_rows == expected_rows
        original = guarded(Path(git(['rev-parse', '--git-path', 'index']).decode().strip()))
        if not original.is_absolute():
            original = guarded(R / original)
        info = original.stat()
        assert info.st_size <= INDEX_LIMIT
        checksum = index_digest(original)
        backup = guarded(work / 'original-index.gz')
        previous = json.loads(read(P / 'record-publication-index076003/plan.json'))
        assert (previous['original_index_bytes'], previous['original_index_sha256']) == (info.st_size, checksum)
        os.link(guarded(Path(previous['backup'])), backup)
        backup.chmod(0o600)
        h, size = hashlib.sha256(), 0
        with gzip.open(backup, 'rb') as stream:
            for block in iter(lambda: stream.read(65536), b''):
                size += len(block); assert size <= INDEX_LIMIT
                h.update(block)
        assert size == info.st_size and h.hexdigest() == checksum == index_digest(original)
        before = tree_rows(base)
        paths = {str(path.relative_to(R)): path for path in walk(F)}
        paths.update({relative: guarded(R / relative) for relative in NATIVE})
        updates = []
        for relative, path in sorted(paths.items()):
            assert owned(relative)
            raw = read(path)
            mode_bits = path.stat().st_mode
            assert stat.S_ISREG(mode_bits)
            file_mode = '100755' if mode_bits & 0o111 else '100644'
            blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
            if before.get(relative) != (file_mode, blob):
                updates.append(dict(path=relative, mode=file_mode, blob=blob, bytes=len(raw), sha256=sha(raw)))
        for relative in sorted(set(before) - set(paths)):
            updates.append(dict(path=relative, mode='0', blob='0' * 40))
        assert updates
        plan = dict(base=base, branch=BRANCH, original_index=str(original), original_index_sha256=checksum,
            original_index_bytes=info.st_size, backup=str(backup), nonowned_staging=nonowned(), updates=updates,
            controller_sha256=sha(read(Path(__file__))), source_manifest=quality['files_manifest'])
        from git_tree_budget076 import measure
        plan['tree_budget'] = measure(plan)
        guarded(work / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
        guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
        sync_retained([backup, work / 'plan.json', work / 'controller.py'], [work, work.parent])
        print(json.dumps(dict(mode=mode, changed_paths=len(updates), index_backup_bytes=backup.stat().st_size)))
        return
    plan = json.loads(read(work / 'plan.json'))
    assert plan['controller_sha256'] == sha(read(Path(__file__)))
    if mode == 'stage':
        assert git(['rev-parse', 'HEAD']).decode().strip() == plan['base']
        original = guarded(Path(plan['original_index']))
        assert index_digest(original) == plan['original_index_sha256'] and nonowned() == plan['nonowned_staging']
        from publication_pack076 import install_owned_blobs
        install_owned_blobs(plan['updates'], work)
        records = []
        for row in plan['updates']:
            assert owned(row['path'])
            if row['mode'] != '0':
                raw = read(guarded(R / row['path']))
                assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
                assert hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() == row['blob']
            records.append((row['mode'] + ' ' + row['blob'] + '\t' + row['path']).encode() + b'\0')
        payload = b''.join(records)
        git(['update-index', '--index-version=4', '-z', '--index-info'], payload, alternate=True)
        # Derive the exact next real index privately; no filesystem refresh occurs.
        ready_root = guarded(P / ('tmp/publication-real-index076' + name))
        ready_root.mkdir(mode=0o700, exist_ok=False)
        ready = guarded(ready_root / 'index')
        info = original.stat()
        assert info.st_size <= INDEX_LIMIT and info.st_uid == os.getuid()
        with original.open('rb') as source, ready.open('xb') as target:
            os.fchmod(target.fileno(), 0o600)
            for block in iter(lambda: source.read(65536), b''):
                target.write(block)
            target.flush(); os.fsync(target.fileno())
        assert index_digest(ready) == plan['original_index_sha256']
        git(['update-index', '--index-version=4', '-z', '--index-info'], payload, index_path=ready)
        assert nonowned(index_path=ready) == plan['nonowned_staging']
        prepared_sha = index_digest(ready)
        required = ready.stat().st_size + 65536
        assert required <= INDEX_LIMIT
        v = os.statvfs(original.parent)
        assert v.f_bavail * v.f_frsize >= FLOOR + required
        reserve = json.loads(read(P / ('record-index-reserve076' + name) / 'plan.json'))
        restore_bytes = sum(((row['bytes'] + v.f_frsize - 1) // v.f_frsize) * v.f_frsize for row in reserve['rows'])
        next_blocks = ((ready.stat().st_size + v.f_frsize - 1) // v.f_frsize) * v.f_frsize
        final_free = v.f_bavail * v.f_frsize - next_blocks + info.st_blocks * 512 - restore_bytes
        assert final_free >= FLOOR + plan['tree_budget']['filesystem_rounded_bytes'] + plan['tree_budget']['additional_commit_ref_allowance_bytes']
        assert index_digest(original) == plan['original_index_sha256']
        lock = guarded(original.with_name('index.lock'))
        descriptor = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, 'wb') as target, ready.open('rb') as source:
            os.fchmod(target.fileno(), stat.S_IMODE(info.st_mode))
            os.fchown(target.fileno(), info.st_uid, info.st_gid)
            for block in iter(lambda: source.read(65536), b''):
                target.write(block)
            target.flush(); os.fsync(target.fileno())
        assert index_digest(lock) == prepared_sha
        assert index_digest(original) == plan['original_index_sha256']
        os.replace(lock, original)
        sync_retained([original], [original.parent])
        assert index_digest(original) == prepared_sha
        assert nonowned() == plan['nonowned_staging']
        guarded(work / 'staged.json').write_text(json.dumps(dict(changed_paths=len(records), unrelated_staging_preserved=True)) + '\n')
    elif mode == 'commit':
        assert guarded(work / 'staged.json').exists() and nonowned() == plan['nonowned_staging']
        assert git(['rev-parse', 'HEAD']).decode().strip() == plan['base']
        tree = git(['write-tree'], alternate=True).decode().strip()
        assert tree == plan['tree_budget']['root_tree']
        changed = git(['diff-tree', '--no-commit-id', '--name-only', '-r', '-z', plan['base'], tree]).decode().split('\0')
        assert {path for path in changed if path} == {row['path'] for row in plan['updates']}
        message = 'Preserve exact borrowed replay and complete negative performance result\n\nBorrow decoded record values only under the existing strict canonical predicate, with unchanged text fallback and validation. Full final-source canonical056/quality021 passes13 gates,1998 Rust pass occurrences,42 Python checks and1631 Native inputs. Retain512 measured operations,32 warmups,546 full original pairs,3030 byte-identical cross-binary files and five exact no-append recoveries. Large-population product p50 remains157-162ms and p95 remains176-197ms: no useful total speedup and50/100ms target unmet. Preserve genuine red/green controls, setup/resource failures and complete historical evidence. Whole-source P1-P8, full lifecycle and independent release remain open; no deployment or trust/finality change.\n'
        commit = git(['commit-tree', tree, '-p', plan['base']], message.encode()).decode().strip()
        git(['update-ref', BRANCH, commit, plan['base']])
        result = dict(commit=commit, parent=plan['base'], tree=tree, changed_paths=len(plan['updates']),
            unrelated_staging_preserved=True, cached_operations_only=True, source_manifest=quality['files_manifest'])
        guarded(work / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(result))
        return
    else:
        result = json.loads(read(work / 'result.json'))
        git(['push', 'origin', result['commit'] + ':' + BRANCH])
        remote = git(['ls-remote', 'origin', BRANCH]).decode().split()[0]
        assert remote == result['commit']
        result['remote_verified'] = True
        guarded(work / 'push-result.json').write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(result))
        return
    print(json.dumps(dict(mode=mode, unrelated_staging_preserved=True)))


if __name__ == '__main__':
    main()
