"""Preserve one additional published duplicate after index-space refusal."""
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
from publication067 import index_digest

assert not guarded(P / 'active-tree.json').exists()
plan = json.loads(read(P / 'prepared-replay-publication-index067001/plan.json'))
assert index_digest(Path(plan['original_index'])) == plan['original_index_sha256']
relative = 'specs/038-core-production-readiness/evidence/native-primitive-pilot-001/inputs.tar.xz'
source = guarded(R / relative)
assert str(source) not in {row['path'] for row in json.loads(read(P / 'prepared-replay-retention067001/manifest.json'))['entries']}
info = source.lstat()
assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1
raw = read(source)
base = 'cd356a8d48f6bb13e1f8ef345956ea1cc818020b'
git = '/nix/store/q9wb526c4vn8mz2sh24hpfxha83vqbsf-git-2.54.0/bin/git'
assert raw == subprocess.check_output([git, 'show', base + ':' + relative], cwd=R, timeout=30)
stage = guarded(P / 'publication-primitive-mirror067001')
stage.mkdir(mode=0o700, exist_ok=False)
mirror = guarded(stage / 'inputs.tar.xz')
with mirror.open('xb') as stream:
    stream.write(raw); stream.flush(); os.fsync(stream.fileno())
mirror.chmod(0o400)
assert read(mirror) == raw
row = dict(format='core038.published-archive-reference.v1', git_path=relative,
    published_commit=base, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(), private_mirror=str(mirror),
    git_blob=subprocess.check_output([git, 'rev-parse', base + ':' + relative], cwd=R, text=True, timeout=30).strip(),
    original_mode=stat.S_IMODE(info.st_mode), original_uid=info.st_uid, original_gid=info.st_gid,
    original_inode=info.st_ino, original_atime_ns=info.st_atime_ns, original_mtime_ns=info.st_mtime_ns,
    restore_argv=[git, 'show', base + ':' + relative], restore_destination=relative,
    restoration='Restore complete exact bytes from published Git or fsynced full private mirror, verify full bytes/SHA/mode/owner/times before historical raw-only consumers.',
    qualification='Published Git object, complete worktree body and complete newly fsynced private mirror agree byte for byte before unlink. Outside frozen067 inputs. No proof or semantic acceptance changes.')
for path in [source.parent / 'archive-reference.json', F / 'evidence/prepared-replay-publication-capacity067002.json']:
    with guarded(path).open('x') as stream:
        stream.write(json.dumps(row, indent=2) + '\n'); stream.flush(); os.fsync(stream.fileno())
with guarded(source.parent / 'RESTORE-067.md').open('x') as stream:
    stream.write('# Published archive restoration\n\nThe full body remains in [published Git](https://github.com/kallistoteles/behavior-ir-core/blob/' + base + '/' + relative + ') and a complete fsynced private mirror. [archive-reference.json](archive-reference.json) records exact identities, metadata and restore command. Restore the original raw path before historical raw-only consumers.\n')
    stream.flush(); os.fsync(stream.fileno())
assert source.lstat().st_ino == info.st_ino and read(source) == read(mirror)
source.unlink()
fd = os.open(source.parent, os.O_RDONLY | os.O_DIRECTORY); os.fsync(fd); os.close(fd)
guarded(P / 'prepared-replay-publication-index067001/stage-refusal.json').write_text(json.dumps(dict(
    reason='Data reserve guard refused after writing owned Git blobs, before either index update.',
    original_index_unchanged=True, additional_preserved_duplicate_bytes=len(raw))) + '\n')
print(json.dumps(dict(duplicate_worktree_bytes_reclaimed=len(raw), original_index_unchanged=True)))
