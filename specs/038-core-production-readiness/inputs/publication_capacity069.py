"""Reclaim two complete published duplicate bodies, reusing existing full mirrors."""
import hashlib
import json
import os
from pathlib import Path
import stat
import resource
import subprocess
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037')]
from runner import read, guarded
from retention_io068 import sync_retained
resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2, 512 * 1024**2))

GIT = '/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git'
BASE = '548182feda479060c25b22b8db5027ed49e5580c'
sha = lambda raw: hashlib.sha256(raw).hexdigest()
assert not guarded(P / 'active-tree.json').exists()
indexed = {row['path'] for row in json.loads(read(P / 'normalization-retention069001/manifest.json'))['entries']}
cases = [
    ('evaluation-operators-pilot-068', P / 'evaluation-operator-retention068002/inputs.tar.xz'),
    ('prepared-replay-pilot-067', P / 'prepared-replay-retention067001/inputs.tar.xz'),
]
prepared = []
for name, mirror in cases:
    relative = 'specs/038-core-production-readiness/evidence/' + name + '/inputs.tar.xz'
    assert not any(part in {'parameters.bin', 'compression_prover_key.bin', 'core.mir'} for part in Path(relative).parts)
    source, mirror = guarded(R / relative), guarded(mirror)
    assert str(source) not in indexed
    info = source.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1
    raw = read(source)
    assert raw == read(mirror)
    assert raw == subprocess.check_output([GIT, 'show', BASE + ':' + relative], cwd=R, timeout=30)
    with mirror.open('rb') as stream:
        os.fsync(stream.fileno())
    destination = guarded(source.parent / 'archive-reference.json')
    notice = guarded(source.parent / 'RESTORE-069.md')
    assert not destination.exists() and not notice.exists()
    row = dict(format='core038.published-archive-reference.v1', git_path=relative,
        published_commit=BASE, bytes=len(raw), sha256=sha(raw), private_mirror=str(mirror),
        git_blob=subprocess.check_output([GIT, 'rev-parse', BASE + ':' + relative], cwd=R, text=True, timeout=30).strip(),
        original_mode=stat.S_IMODE(info.st_mode), original_uid=info.st_uid, original_gid=info.st_gid,
        original_inode=info.st_ino, original_atime_ns=info.st_atime_ns, original_mtime_ns=info.st_mtime_ns,
        restore_argv=[GIT, 'show', BASE + ':' + relative], restore_destination=relative,
        restoration='Restore the complete original bytes from the reachable Git object or existing fsynced full private mirror, verify full bytes/SHA and original mode/owner/times before historical raw-only consumers. Only a duplicate worktree body is removed.',
        qualification='Published Git object, owned worktree body and existing complete private mirror agree byte for byte before unlink. The body is outside frozen069 package inputs. No proof data, source acceptance or resource cap changes.',
        controller_sha256=sha(read(Path(__file__))), validation_acceptance=False)
    prepared.append((source, mirror, destination, notice, row))
for source, mirror, destination, notice, row in prepared:
    with destination.open('xb') as stream:
        stream.write((json.dumps(row, indent=2) + '\n').encode()); stream.flush(); os.fsync(stream.fileno())
    with notice.open('x') as stream:
        stream.write('# Published archive restoration\n\nThe full archive remains in [published Git](https://github.com/kallistoteles/behavior-ir-core/blob/' + BASE + '/' + row['git_path'] + ') and a complete verified private mirror. [archive-reference.json](archive-reference.json) records exact identities, metadata and restoration. Restore the original raw path before historical raw-only consumers. Original results retain their scope.\n')
        stream.flush(); os.fsync(stream.fileno())
    sync_retained([mirror, destination, notice], [mirror.parent, mirror.parent.parent, destination.parent, destination.parent.parent])
    assert source.lstat().st_ino == row['original_inode'] and source.lstat().st_nlink == 1
    assert sha(read(source)) == sha(read(mirror)) == row['sha256']
    source.unlink()
    fd = os.open(source.parent, os.O_RDONLY | os.O_DIRECTORY)
    os.fsync(fd); os.close(fd)
result = dict(format='core038.publication-capacity-result.v1',
    duplicate_worktree_bytes_reclaimed=sum(row['bytes'] for *_, row in prepared),
    references=[str(destination.relative_to(R)) for _, _, destination, _, _ in prepared],
    controller_sha256=sha(read(Path(__file__))),
    scope='Publication/index reserve only; all complete archive bytes preserved in published Git and existing fsynced mirrors. No Native, caps, trust/finality/identity or historical acceptance change.')
target = guarded(F / 'evidence/normalization-publication-capacity069001.json')
with target.open('x') as stream:
    stream.write(json.dumps(result, indent=2) + '\n'); stream.flush(); os.fsync(stream.fileno())
print(json.dumps(result))
