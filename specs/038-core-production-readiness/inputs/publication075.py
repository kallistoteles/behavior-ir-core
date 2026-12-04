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
from prepared_replay_retain067 import walk
from source_manifest import verify

G = '/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git'
ALT = P / 'shared-record-publication-index065001/index'
BRANCH = 'refs/heads/research/038-core-production-readiness-20261129'
PREFIX = str(F.relative_to(R))
NATIVE = {'crates/behavior-core/src/invocation.rs', 'crates/behavior-core/src/invocation/replay.rs', 'crates/behavior-core/src/record.rs'}
FLOOR = 4009754624
INDEX_LIMIT = 40 * 1024**2
sha = lambda raw: hashlib.sha256(raw).hexdigest()


def owned(name):
    return name.startswith(PREFIX + '/') or name in NATIVE


def git(args, data=None, alternate=False):
    env = dict(os.environ)
    if alternate:
        env['GIT_INDEX_FILE'] = str(ALT)
    command = [G, '-c', 'gc.auto=0', '-c', 'maintenance.auto=false', '-c', 'core.preloadindex=false',
        '-c', 'index.threads=1', '-c', 'pack.threads=1', *args]
    child = subprocess.run(command, cwd=R, env=env, input=data, capture_output=True, timeout=120)
    if child.returncode:
        raise RuntimeError(child.stderr.decode())
    return child.stdout


def nonowned():
    raw = git(['ls-files', '--stage', '-z'])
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
    assert mode in ['prepare', 'stage', 'commit', 'push'] and name in ['001']
    assert not guarded(P / 'active-tree.json').exists()
    quality = json.loads(read(F / 'evidence/current-native-quality-020.json'))
    verify(R, F / 'evidence', quality['files_manifest'])
    work = guarded(P / ('record-publication-index075' + name))
    if mode == 'prepare':
        work.mkdir(mode=0o700, exist_ok=False)
        base = git(['rev-parse', 'HEAD']).decode().strip()
        expected = '4917d55b450437ab7e0d99ee743eb690f2933f31'
        assert base == expected and git(['symbolic-ref', 'HEAD']).decode().strip() == BRANCH
        assert not git(['diff', '--cached', '--name-only', base], alternate=True)
        original = guarded(Path(git(['rev-parse', '--git-path', 'index']).decode().strip()))
        if not original.is_absolute():
            original = guarded(R / original)
        info = original.stat()
        assert info.st_size <= INDEX_LIMIT
        checksum = index_digest(original)
        backup = guarded(work / 'original-index.gz')
        with original.open('rb') as source, backup.open('xb') as target:
            with gzip.GzipFile(filename='', mode='wb', fileobj=target, compresslevel=1, mtime=0) as encoded:
                for block in iter(lambda: source.read(65536), b''):
                    encoded.write(block)
            target.flush(); os.fsync(target.fileno())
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
        guarded(work / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
        guarded(work / 'controller.py').write_bytes(read(Path(__file__)))
        print(json.dumps(dict(mode=mode, changed_paths=len(updates), index_backup_bytes=backup.stat().st_size)))
        return
    plan = json.loads(read(work / 'plan.json'))
    assert plan['controller_sha256'] == sha(read(Path(__file__)))
    if mode == 'stage':
        assert git(['rev-parse', 'HEAD']).decode().strip() == plan['base']
        original = guarded(Path(plan['original_index']))
        assert index_digest(original) == plan['original_index_sha256'] and nonowned() == plan['nonowned_staging']
        records = []
        for row in plan['updates']:
            assert owned(row['path'])
            if row['mode'] != '0':
                raw = read(guarded(R / row['path']))
                assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
                assert git(['hash-object', '-w', '--stdin'], raw).decode().strip() == row['blob']
            records.append((row['mode'] + ' ' + row['blob'] + '\t' + row['path']).encode() + b'\0')
        payload = b''.join(records)
        git(['update-index', '--index-version=4', '-z', '--index-info'], payload, alternate=True)
        measured = json.loads(read(P / 'publication-format068001/result.json'))
        required = max(measured['real_v4_bytes'], guarded(ALT).stat().st_size) + 1024**2
        assert os.statvfs(original.parent).f_bavail * os.statvfs(original.parent).f_frsize >= FLOOR + required
        assert index_digest(original) == plan['original_index_sha256']
        git(['update-index', '--index-version=4', '-z', '--index-info'], payload)
        assert original.stat().st_size <= required
        assert nonowned() == plan['nonowned_staging']
        guarded(work / 'staged.json').write_text(json.dumps(dict(changed_paths=len(records), unrelated_staging_preserved=True)) + '\n')
    elif mode == 'commit':
        assert guarded(work / 'staged.json').exists() and nonowned() == plan['nonowned_staging']
        assert git(['rev-parse', 'HEAD']).decode().strip() == plan['base']
        tree = git(['write-tree'], alternate=True).decode().strip()
        changed = git(['diff-tree', '--no-commit-id', '--name-only', '-r', '-z', plan['base'], tree]).decode().split('\0')
        assert {path for path in changed if path} == {row['path'] for row in plan['updates']}
        message = 'Reuse decoded current record and retain complete original validation\n\nMove already decoded common fields into the unchanged validator after existing profile and child checks. Preserve genuine decoder red, final45-test green and full canonical052/quality020:13 stages,1996 Rust pass occurrences,42 Python checks,1631 source inputs. Retain512 measured operations,32 warmups,546 exact original pairs,3030 byte-identical cross-binary files and five exact no-append recoveries. Large cells still miss50/100ms and observed changes are mixed. Whole-source P1-P8, full lifecycle/all-work qualification and independent release remain open. Preserve old evidence, failure meanings and private staging; no trust/finality change.\n'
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
