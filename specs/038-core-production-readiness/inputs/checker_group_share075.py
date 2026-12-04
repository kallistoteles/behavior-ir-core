"""Share complete closed immutable checker inode groups without dropping a raw path."""
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import stat
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded
from cache_checker_preserve import digest
from retention_io068 import sync_retained

resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
resource.setrlimit(resource.RLIMIT_AS, (256 * 1024**2, 256 * 1024**2))
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
assert not guarded(P / 'active-tree.json').exists()
receipt = read(E / 'canonical-050/receipt.json')
after = read(E / 'canonical-050-source-after.json')
r, a = json.loads(receipt), json.loads(after)
assert r['tree_empty'] and r['group_empty'] and not r['leftovers_killed'] and a['source_unchanged']
assert r['stop_reason'] == 'CacheGrowthLimit'
sha = lambda b: hashlib.sha256(b).hexdigest()
expected_sha = '67cc9935885df98a1da699db3fa39f6a136c3e50289560e5f37d40b4e0bff733'
groups = {}
for root in sorted(P.iterdir()):
    if not re.fullmatch('[a-z0-9-]+-(checks|proofs)', root.name):
        continue
    for entry in sorted(os.scandir(guarded(root)), key=lambda entry: entry.name):
        if entry.name in ['parameters.bin', 'compression_prover_key.bin', 'core.mir']:
            continue
        path = guarded(Path(entry.path) / 'compiled/kernel-literal-replay')
        try:
            st = path.lstat()
        except FileNotFoundError:
            continue
        if not (stat.S_ISREG(st.st_mode) and st.st_uid == os.getuid()
                and st.st_mode & 0o111 and 0 < st.st_size <= 512 * 1024**2):
            continue
        groups.setdefault((st.st_dev, st.st_ino), []).append((path, st))
selected = []
for key, aliases in groups.items():
    with aliases[0][0].open('rb') as stream:
        size, checksum = digest(stream)
    if checksum != expected_sha:
        continue
    assert size == 119778536 and len(aliases) == aliases[0][1].st_nlink
    rows = []
    for path, st in aliases:
        assert (st.st_dev, st.st_ino, st.st_size) == (*key, size)
        rows.append(dict(path=str(path.relative_to(P)), mode=stat.S_IMODE(st.st_mode), uid=st.st_uid,
            gid=st.st_gid, mtime_ns=st.st_mtime_ns, atime_ns=st.st_atime_ns))
    selected.append(dict(inode=key[1], device=key[0], links=len(rows), bytes=size, sha256=checksum, aliases=rows))
selected.sort(key=lambda group: (-group['links'], group['aliases'][0]['path']))
assert len(selected) == 3 and sum(group['links'] for group in selected) == 216
anchor = selected[0]
anchor_path = guarded(P / anchor['aliases'][0]['path'])
identity = tuple(anchor['aliases'][0][key] for key in ['mode', 'uid', 'gid'])
assert all(tuple(row[key] for key in ['mode', 'uid', 'gid']) == identity
           for group in selected for row in group['aliases'])
stage = guarded(P / 'checker-group-share075001')
stage.mkdir(mode=0o700, exist_ok=False)
controller = guarded(stage / 'controller.py')
controller.write_bytes(read(Path(__file__)))
plan = dict(format='core038.closed-checker-group-sharing075.v1', groups=selected,
    anchor=str(anchor_path.relative_to(P)), sha256=expected_sha, controller_sha256=sha(read(controller)),
    closure_receipt_sha256=sha(receipt), closure_source_after_sha256=sha(after),
    restoration='Every raw path and byte, mode and owner remains. These closed aliases are immutable. Before any historical consumer requiring independent mutation or original timestamps, copy the full anchor into independent exact paths and restore each recorded timestamp. No source, proof export, receipt, failure or validation authority changes.')
plan_path = guarded(stage / 'plan.json')
plan_path.write_text(json.dumps(plan, indent=2) + '\n')
sync_retained([anchor_path, plan_path, controller], [stage, stage.parent])
for group in selected[1:]:
    first = guarded(P / group['aliases'][0]['path'])
    with first.open('rb') as stream:
        assert digest(stream) == (group['bytes'], expected_sha)
    for offset, row in enumerate(group['aliases']):
        path = guarded(P / row['path'])
        st = path.lstat()
        assert (st.st_dev, st.st_ino, st.st_nlink) == (group['device'], group['inode'], group['links'] - offset)
        temporary = guarded(path.parent / '.checker-group-share075-tmp')
        assert not temporary.exists()
        os.link(anchor_path, temporary)
        sync_retained([], [path.parent])
        os.replace(temporary, path)
        sync_retained([], [path.parent])
for group in selected:
    for row in group['aliases']:
        st = guarded(P / row['path']).lstat()
        assert (st.st_dev, st.st_ino, st.st_nlink, st.st_size) == (anchor['device'], anchor['inode'], 216, anchor['bytes'])
        assert (stat.S_IMODE(st.st_mode), st.st_uid, st.st_gid) == identity
with anchor_path.open('rb') as stream:
    assert digest(stream) == (anchor['bytes'], expected_sha)
result = dict(format='core038.closed-checker-group-sharing075-result.v1', raw_paths_preserved=216,
    unique_bytes_reclaimed=sum(group['bytes'] for group in selected[1:]), sha256=expected_sha,
    all_raw_paths_bytes_modes_owners_preserved=True, validation_acceptance=False, whole_product_complete=False)
guarded(E / 'checker-group-sharing075-plan.json').write_bytes(read(plan_path))
guarded(E / 'checker-group-sharing075-result.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result))
