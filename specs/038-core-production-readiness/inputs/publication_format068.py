"""Measure Git's compact index encoding using private copies; preserve real staging."""
import gzip
import json
import os
from pathlib import Path
import stat
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from publication067 import git, index_digest, nonowned, ALT, INDEX_LIMIT
from retention_io068 import sync_retained

assert not guarded(P / 'active-tree.json').exists()
assert git(['rev-parse', 'HEAD']).decode().strip() == '216ee6461aa10639e45cb07bb6547855fe33b1f4'
assert not git(['diff', '--cached', '--name-only', 'HEAD'], alternate=True)
stage = guarded(P / 'publication-format068001')
stage.mkdir(mode=0o700, exist_ok=False)
original = guarded(Path(git(['rev-parse', '--git-path', 'index']).decode().strip()))
before = nonowned()
rows = {}
for name, path in [('alternate', guarded(ALT)), ('original', original)]:
    info, checksum = path.stat(), index_digest(path)
    assert info.st_size <= INDEX_LIMIT
    backup = guarded(stage / (name + '-index.gz'))
    with path.open('rb') as source, backup.open('xb') as output:
        with gzip.GzipFile(filename='', fileobj=output, mode='wb', compresslevel=1, mtime=0) as encoded:
            for block in iter(lambda: source.read(65536), b''):
                encoded.write(block)
        output.flush(); os.fsync(output.fileno())
    rows[name] = dict(path=str(path), bytes=info.st_size, sha256=checksum, backup=str(backup),
        mode=stat.S_IMODE(info.st_mode))
guarded(stage / 'before.json').write_text(json.dumps(rows, indent=2) + '\n')
sync_retained([stage / 'before.json', *[row['backup'] for row in rows.values()]], [stage, stage.parent])

def restore_private(row):
    total = 0
    with gzip.open(guarded(row['backup']), 'rb') as source, guarded(ALT).open('wb') as output:
        for block in iter(lambda: source.read(65536), b''):
            total += len(block); assert total <= INDEX_LIMIT
            output.write(block)
        output.flush(); os.fsync(output.fileno())
    os.chmod(ALT, rows['alternate']['mode'])
    assert total == row['bytes'] and index_digest(ALT) == row['sha256']
    sync_retained([ALT], [ALT.parent])

restore_private(rows['original'])
git(['update-index', '--index-version=4'], alternate=True)
real_v4_bytes = guarded(ALT).stat().st_size
restore_private(rows['alternate'])
git(['update-index', '--index-version=4'], alternate=True)
assert not git(['diff', '--cached', '--name-only', 'HEAD'], alternate=True)
assert index_digest(original) == rows['original']['sha256'] and nonowned() == before
result = dict(format='core038.publication-index-format068.v1', index_version=4,
    real_original_bytes=rows['original']['bytes'], real_v4_bytes=real_v4_bytes,
    alternate_before_bytes=rows['alternate']['bytes'], alternate_v4_bytes=guarded(ALT).stat().st_size,
    original_index_unchanged=True, nonowned_staging_unchanged=True, no_worktree_refresh=True,
    private_backups_contain_staging_do_not_publish=True)
guarded(stage / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
guarded(F / 'evidence/publication-index-format068.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
