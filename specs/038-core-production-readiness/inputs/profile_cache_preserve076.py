"""Preserve complete closed release/analysis-cache inode groups before reclamation."""
import gzip
import hashlib
import io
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
from retention_io068 import sync_retained

resource.setrlimit(resource.RLIMIT_CPU, (240, 240))
resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2, 512 * 1024**2))
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
assert not guarded(P / 'active-tree.json').exists()
receipt = read(E / 'borrowed076-store-work001/receipt.json')
after = read(E / 'borrowed076-store-work001-source-after.json')
r, a = json.loads(receipt), json.loads(after)
assert r['exit_code'] == 0 and r['stop_reason'] is None and r['tree_empty'] and r['group_empty']
assert not r['leftovers_killed'] and a['source_unchanged']
sha = lambda b: hashlib.sha256(b).hexdigest()
blocked = {'parameters.bin', 'compression_prover_key.bin', 'core.mir'}

def files(root):
    # Filter before metadata, including directory classification.
    for entry in sorted(os.scandir(guarded(root)), key=lambda entry: entry.name):
        if entry.name in blocked:
            continue
        path = guarded(Path(entry.path))
        st = path.lstat()
        if stat.S_ISDIR(st.st_mode):
            yield from files(path)
        elif stat.S_ISREG(st.st_mode):
            yield path, st

groups = {}
mode = sys.argv[1] if len(sys.argv) > 1 else 'profiles'
assert mode == 'profiles'
label = sys.argv[2] if len(sys.argv) > 2 else '001'
assert re.fullmatch('[0-9]{3}', label)
def compiled_files(root):
    # Directory metadata is inspected without following links. Reject protected
    # names first; guard each selected regular file again before reading it.
    for entry in sorted(os.scandir(root), key=lambda entry: entry.name):
        if entry.name in blocked or entry.name.startswith('cleanup126'):
            continue
        if root == P and entry.name in ['tmp', 'target', 'typing-target', 'native-typing-mir', 'sdk']:
            continue
        st = entry.stat(follow_symlinks=False)
        if stat.S_ISDIR(st.st_mode):
            yield from compiled_files(Path(entry.path))
        elif stat.S_ISREG(st.st_mode) and entry.name.endswith(('.olean', '.olean.private', '.olean.server', '.ilean')):
            yield Path(entry.path), st
def candidates():
    if mode == 'profiles':
        for root in [P / 'target/release', P / 'typing-target']:
            yield from files(root)
    elif mode == 'proof-reports':
        for rel in ['typing-proofs/operands004/check/wrong-root-proof.jsonl',
                    'typing-proofs/operands004/check/export-roots/stdout.txt',
                    'typing-proofs/operands001/check/wrong-root-proof.jsonl',
                    'typing-proofs/operands001/check/export-roots/stdout.txt',
                    'registry-construction-checks/registry057benign001/check/export-roots/stdout.txt']:
            path = guarded(P / rel)
            yield path, path.lstat()
    else:
        yield from compiled_files(guarded(P))

for path, st in candidates():
        minimum = 32 * 1024 if mode == 'proof-compiled-small' else 256 * 1024
        if st.st_uid != os.getuid() or not minimum <= st.st_size <= 32 * 1024**2:
            continue
        if not (path.suffix in ['.rlib','.rmeta','.o','.a','.so','.dylib'] or st.st_mode & 0o111):
            continue
        groups.setdefault((st.st_dev, st.st_ino), []).append((path, st))
selected = []
for key, aliases in groups.items():
    if len(aliases) != aliases[0][1].st_nlink:
        continue  # An unselected external name keeps the inode outside this scope.
    rows = []
    first = read(guarded(aliases[0][0]))
    for path, st in aliases:
        assert read(guarded(path)) == first
        rows.append(dict(path=str(path.relative_to(P)), mode=stat.S_IMODE(st.st_mode),
            uid=st.st_uid, gid=st.st_gid, mtime_ns=st.st_mtime_ns, atime_ns=st.st_atime_ns))
    selected.append(dict(bytes=len(first), sha256=sha(first), inode=key[1], device=key[0], aliases=rows))
selected.sort(key=lambda row: (-row['bytes'], row['aliases'][0]['path']))
if mode == 'profiles':
    # One prospective512MiB cohort, not an unbounded archive operation.
    bounded, total = [], 0
    for row in selected:
        if len(bounded) < 1024 and total + row['bytes'] <= 512 * 1024**2:
            bounded.append(row)
            total += row['bytes']
    selected = bounded
assert 0 < len(selected) <= 1024 and sum(row['bytes'] for row in selected) <= 512 * 1024**2
prefix = {'profiles':'closed-profile-cache076', 'proof-reports':'closed-proof-report-cache075',
          'proof-compiled':'closed-proof-compiled-cache075',
          'proof-compiled-small':'closed-proof-compiled-small-cache075'}[mode]
stage = guarded(P / (prefix + label))
stage.mkdir(mode=0o700, exist_ok=False)
guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
for i, row in enumerate(selected):
    row['gzip_path'] = str(stage / (str(i) + '.gz'))
plan = dict(format='core038.closed-profile-cache075.v1', groups=selected,
    controller_sha256=sha(read(Path(__file__))), closure_receipt_sha256=sha(receipt),
    closure_source_after_sha256=sha(after), closed_producer_exit_code=0,
    scope=({'profiles':'Only complete closed owned release and analysis compilation caches. Current debug/test caches, frozen private executables, sources, generated proofs, SDKs and protected artifacts are excluded.',
            'proof-reports':'Only five explicitly named complete closed historical proof stdout/negative-control reports. Their full original bytes are retained. Current debug/test caches, actual sources/generated proofs, SDKs, executables and protected artifacts remain.',
            'proof-compiled':'At most512MiB of complete closed owned compiled Lean cache inode groups. Only .olean/.olean.private/.olean.server/.ilean regular files, all aliases within this scope. Actual .lean/Rust sources, complete proof exports/results, executables, current debug/test caches, SDKs, protected cleanup126 and protected artifacts remain. Restore every exact compiled alias before historical raw-only consumers.',
            'proof-compiled-small':'Same complete closed owned compiled Lean cache scope, with32KiB minimum individual size; maximum32MiB perfile/512MiB rawcohort/1024groups and everyphysical/perrun cap unchanged. Actual sources, complete exports/results, executables, current debug/test caches, SDKs and protected artifacts remain. Every exact original is retained before unlink; restore before old raw-only consumers.'}[mode]),
    restoration='Before historical raw/cache-sensitive consumers restore complete decoded bytes to every exact alias path; verify SHA/bytes/mode/owner/timestamps and recreate each recorded hardlink group. No source or proof acceptance follows.')
plan_path = guarded(stage / 'plan.json')
plan_path.write_text(json.dumps(plan, indent=2) + '\n')
results = []
for row in selected:
    first = guarded(P / row['aliases'][0]['path'])
    raw = read(first)
    assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
    target = guarded(Path(row['gzip_path']))
    encoded = gzip.compress(raw, compresslevel=1, mtime=0)
    with target.open('xb') as stream:
        stream.write(encoded)
        stream.flush()
        os.fsync(stream.fileno())
    with gzip.GzipFile(fileobj=io.BytesIO(read(target))) as stream:
        assert stream.read(32 * 1024**2 + 1) == raw
    sync_retained([target, plan_path], [stage, stage.parent])
    for offset, alias in enumerate(row['aliases']):
        path = guarded(P / alias['path'])
        st = path.lstat()
        assert (st.st_dev, st.st_ino, st.st_nlink) == (row['device'], row['inode'], len(row['aliases']) - offset)
        assert sha(read(path)) == row['sha256']
        path.unlink()
    results.append(dict(gzip_path=str(target), gzip_bytes=len(encoded), gzip_sha256=sha(encoded)))
result = dict(format='core038.closed-profile-cache075-result.v1', groups=len(selected),
    names=sum(len(row['aliases']) for row in selected),
    net_bytes_reclaimed=sum(row['bytes'] for row in selected) - sum(row['gzip_bytes'] for row in results),
    full_originals_retained=True, validation_acceptance=False, payloads=results)
public_prefix = prefix if label == '001' else prefix + '-' + label
if mode in ['proof-compiled', 'proof-compiled-small']:
    encoded_plan = gzip.compress(read(plan_path), compresslevel=1, mtime=0)
    assert gzip.decompress(encoded_plan) == read(plan_path)
    guarded(E / (public_prefix + '-plan.json.gz')).write_bytes(encoded_plan)
else:
    guarded(E / (public_prefix + '-plan.json')).write_bytes(read(plan_path))
guarded(E / (public_prefix + '-result.json')).write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps({key: value for key, value in result.items() if key != 'payloads'}))
