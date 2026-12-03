"""Preserve published duplicate bodies before bounded, scoped Git-index writes."""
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
sys.path[:0] = [str(R / 'experiments/kernel037')]
from runner import read, guarded

sha = lambda raw: hashlib.sha256(raw).hexdigest()
plan = json.loads(read(F / 'inputs/publication-capacity-plan-065.json'))
assert not guarded(P / 'active-tree.json').exists()
assert plan['git_commit'] == '73999ad1bd0b9e7449cf9c3961338b24e950401f'
stage = guarded(P / 'shared-record-publication-capacity065001')
stage.mkdir(mode=0o700, exist_ok=False)
guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
guarded(stage / 'plan.json').write_bytes(read(F / 'inputs/publication-capacity-plan-065.json'))
indexed = {row['path'] for row in json.loads(read(P / 'shared-record-retention065002/manifest.json'))['entries']}
prepared = []
for i, relative in enumerate(plan['archives']):
    assert relative.startswith('specs/038-core-production-readiness/evidence/')
    assert Path(relative).name == 'inputs.tar.xz' and '..' not in Path(relative).parts
    assert not any(part in {'parameters.bin', 'compression_prover_key.bin', 'core.mir'} for part in Path(relative).parts)
    source = guarded(R / relative)
    assert str(source) not in indexed
    info = source.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1
    raw = read(source)
    assert raw == subprocess.check_output(['git', 'show', plan['git_commit'] + ':' + relative], cwd=R)
    destination = guarded(source.parent / 'archive-reference.json')
    assert not destination.exists()
    mirror = guarded(stage / (str(i) + '.tar.xz'))
    with mirror.open('xb') as stream:
        stream.write(raw); stream.flush(); os.fsync(stream.fileno())
    mirror.chmod(0o400)
    assert read(mirror) == raw
    row = dict(format='core038.published-archive-reference.v1', git_path=relative,
               published_commit=plan['git_commit'], bytes=len(raw), sha256=sha(raw),
               git_blob=subprocess.check_output(['git', 'rev-parse', plan['git_commit'] + ':' + relative], cwd=R, text=True).strip(),
               private_mirror=str(mirror), original_mode=stat.S_IMODE(info.st_mode),
               original_uid=info.st_uid, original_gid=info.st_gid, original_inode=info.st_ino,
               original_atime_ns=info.st_atime_ns, original_mtime_ns=info.st_mtime_ns,
               restore_argv=['git', 'show', plan['git_commit'] + ':' + relative],
               restore_destination=relative,
               restoration='Restore the exact original path from the reachable Git object or complete private mirror; verify full bytes/SHA and original mode/owner/times before historical raw-only consumers. Only a duplicate worktree body is removed. No historical or application acceptance changes.',
               qualification='The full published Git object, full owned worktree body and fsynced complete private mirror agree byte for byte before unlink. The body is outside the frozen065 package inputs. Protected artifact paths are excluded before metadata access.',
               controller_sha256=sha(read(Path(__file__))), validation_acceptance=False)
    encoded = (json.dumps(row, indent=2) + '\n').encode()
    with destination.open('xb') as stream:
        stream.write(encoded); stream.flush(); os.fsync(stream.fileno())
    notice = guarded(source.parent / 'RESTORE-065.md')
    assert not notice.exists()
    notice.write_text('# Published archive restoration\n\nThe full archive remains in [published Git](https://github.com/kallistoteles/behavior-ir-core/blob/' + plan['git_commit'] + '/' + relative + ') and a complete verified private mirror. [archive-reference.json](archive-reference.json) records exact original bytes, digest, metadata and restore command. Restore the original raw path before historical raw-only consumers. Historical results retain their original scope.\n')
    prepared.append((source, row))
for source, row in prepared:
    assert source.lstat().st_ino == row['original_inode'] and source.lstat().st_nlink == 1
    assert sha(read(source)) == sha(read(Path(row['private_mirror']))) == row['sha256']
    source.unlink()
    fd = os.open(source.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)
result = dict(format='core038.publication-capacity-result.v1',
              duplicate_worktree_bytes_reclaimed=sum(row['bytes'] for _, row in prepared),
              references=[str(source.parent.relative_to(R) / 'archive-reference.json') for source, _ in prepared],
              plan_sha256=sha(read(F / 'inputs/publication-capacity-plan-065.json')),
              controller_sha256=sha(read(Path(__file__))),
              scope='Git publication/index reserve only; all complete archive bytes preserved. No Native source, resource-cap, trust/finality/identity or proof-acceptance change.')
guarded(F / 'evidence/shared-record-publication-capacity065001.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
