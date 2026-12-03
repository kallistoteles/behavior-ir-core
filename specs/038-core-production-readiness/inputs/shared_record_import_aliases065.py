"""Retain complete canonical import trees; remove only identical closed copies."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded

FORBIDDEN = {'parameters.bin', 'compression_prover_key.bin', 'core.mir'}
sha = lambda raw: hashlib.sha256(raw).hexdigest()


def transport(path):
    path = guarded(path)
    if path.exists():
        return read(path)
    with gzip.GzipFile(fileobj=io.BytesIO(read(guarded(Path(str(path) + '.gz'))))) as stream:
        raw = stream.read(32 * 1024**2 + 1)
    assert len(raw) <= 32 * 1024**2
    return raw


def metadata(info):
    return dict(mode=stat.S_IMODE(info.st_mode), uid=info.st_uid, gid=info.st_gid,
                inode=info.st_ino, device=info.st_dev, atime_ns=info.st_atime_ns, mtime_ns=info.st_mtime_ns)


def capture(context):
    root = guarded(Path(context['imports']['root']))
    expected = {row['path']: row for row in context['imports']['entries']}
    assert len(expected) == len(context['imports']['entries']) <= 20000
    files, directories = {}, []
    for directory, dirs, names in os.walk(root, followlinks=False):
        assert not (set(dirs + names) & FORBIDDEN)
        directory = guarded(Path(directory))
        info = directory.lstat()
        assert stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid()
        directories.append(dict(path=str(directory.relative_to(root)), **metadata(info)))
        for name in sorted(names):
            assert '3c84244afc5e1a4f' not in name
            path = directory / name
            info = path.lstat()
            assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid()
            relative = str(path.relative_to(root))
            assert relative in expected and info.st_size == expected[relative]['bytes'] <= 32 * 1024**2
            files[relative] = dict(path=relative, bytes=info.st_size, sha256=expected[relative]['sha256'], **metadata(info))
    assert set(files) == set(expected)
    return files, directories


assert not guarded(P / 'active-tree.json').exists()
stage = guarded(P / 'shared-record-import-aliases065001')
stage.mkdir(mode=0o700, exist_ok=False)
guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
contexts = {}
for group in ['typing-proofs', 'native-primitive-proofs']:
    for case in sorted(os.listdir(P / group)):
        if not re.fullmatch('[A-Za-z0-9-]+', case):
            continue
        root = guarded(P / group / case)
        subject_path = guarded(root / 'subject.json')
        if not subject_path.is_file():
            continue
        subject_raw = read(subject_path)
        subject = json.loads(subject_raw)
        imports = subject.get('application_imports')
        if not isinstance(imports, dict) or set(imports) != {'format', 'root', 'entries'}:
            continue
        assert imports['root'] == str(root / 'imports')
        if not guarded(root / 'imports').is_dir():
            continue
        contexts[(group, case)] = dict(root=str(root), subject_sha256=sha(subject_raw), imports=imports)
for run in sorted(os.listdir(F / 'evidence')):
    if not re.fullmatch('[a-z0-9-]+', run):
        continue
    try:
        receipt_raw = transport(F / 'evidence' / run / 'receipt.json')
    except (FileNotFoundError, NotADirectoryError):
        continue
    receipt = json.loads(receipt_raw)
    if receipt['exit_code'] not in [0, 1, -9] or receipt['stop_reason'] not in [None, 'CacheGrowthLimit', 'WallLimit']:
        continue
    if not receipt['tree_empty'] or not receipt['group_empty'] or receipt['leftovers_killed']:
        continue
    argv = '\n'.join(receipt['argv'])
    for (group, case), context in contexts.items():
        if 'closure' in context or not re.search(r'(?<![A-Za-z0-9-])' + re.escape(case) + r'(?![A-Za-z0-9-])', argv):
            continue
        if group == 'native-primitive-proofs' and not run.startswith('native-primitive-'):
            continue
        try:
            after_raw = transport(F / 'evidence' / (run + '-source-after.json'))
            if not json.loads(after_raw).get('source_unchanged'):
                continue
            after_sha = sha(after_raw)
        except FileNotFoundError:
            after_sha = None
        ref = receipt['source_subject_ref']
        source = transport(F / 'evidence' / ref['path'])
        assert (len(source), sha(source)) == (ref['bytes'], ref['sha256'])
        context['closure'] = dict(run=run, exit_code=receipt['exit_code'], stop_reason=receipt['stop_reason'],
                                  receipt_sha256=sha(receipt_raw), source_subject_sha256=ref['sha256'],
                                  native_source_after_sha256=after_sha,
                                  scope='Terminal immutable input-cache qualification only; no proof acceptance or missing Native source-after record is fabricated.')
groups = {}
for key, context in contexts.items():
    if 'closure' in context:
        signature = sha(json.dumps(context['imports']['entries'], sort_keys=True).encode())
        groups.setdefault(signature, []).append((key, context))
results = []
verified = {}
for signature, members in groups.items():
    if len(members) < 2:
        continue
    (_, canonical) = members[0]
    canonical_files, canonical_dirs = capture(canonical)
    for relative, row in canonical_files.items():
        path = guarded(Path(canonical['imports']['root']) / relative)
        identity = (row['device'], row['inode'], row['bytes'], row['sha256'])
        if identity not in verified:
            assert sha(read(path)) == row['sha256']
            verified[identity] = True
    for (group, case), context in members[1:]:
        files, directories = capture(context)
        assert set(files) == set(canonical_files)
        for relative, row in files.items():
            path = guarded(Path(context['imports']['root']) / relative)
            identity = (row['device'], row['inode'], row['bytes'], row['sha256'])
            if identity not in verified:
                assert sha(read(path)) == row['sha256']
                verified[identity] = True
        plan = dict(format='core038.closed-import-alias-restoration.v1', target_root=context['imports']['root'],
                    canonical_root=canonical['imports']['root'], target_subject_sha256=context['subject_sha256'],
                    canonical_subject_sha256=canonical['subject_sha256'], target_closure=context['closure'], canonical_closure=canonical['closure'],
                    files=list(files.values()), directories=directories, canonical_directories=canonical_dirs,
                    controller_sha256=sha(read(Path(__file__))), validation_acceptance=False,
                    restoration='Before any historical raw-only consumer, recreate the recorded target directories; copy every complete relative file from the retained canonical import tree; verify bytes/SHA and restore recorded per-file/directory mode/owner/atime/mtime. No source, produced proof export or unique input is removed. Canonical full trees remain. No prior proof acceptance is inherited.')
        raw = json.dumps(plan, indent=2).encode()
        assert len(raw) <= 32 * 1024**2
        destination = guarded(stage / (group + '-' + case + '.json.gz'))
        encoded = gzip.compress(raw, compresslevel=1, mtime=0)
        with destination.open('xb') as stream:
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        with gzip.GzipFile(fileobj=io.BytesIO(read(destination))) as stream:
            assert stream.read(32 * 1024**2 + 1) == raw
        target = guarded(Path(context['imports']['root']))
        for relative, row in files.items():
            path = guarded(target / relative)
            info = path.lstat()
            assert (info.st_ino, info.st_dev, info.st_size) == (row['inode'], row['device'], row['bytes'])
            path.unlink()
        for directory in sorted(directories, key=lambda row: len(Path(row['path']).parts), reverse=True):
            guarded(target / directory['path']).rmdir()
        results.append(dict(group=group, case=case, files=len(files), plan=str(destination), plan_sha256=sha(encoded),
                            canonical_root=canonical['imports']['root'], all_complete_bytes_retained=True))
assert results
summary = dict(format='core038.closed-import-alias-reclamation.v1', cases=results,
               file_paths_removed=sum(row['files'] for row in results), canonical_input_trees_retained=True,
               no_unique_source_or_proof_removed=True, validation_acceptance=False)
guarded(stage / 'result.json').write_text(json.dumps(summary, indent=2) + '\n')
guarded(F / 'evidence/shared-record-import-aliases065001.json').write_text(json.dumps(summary, indent=2) + '\n')
print(json.dumps(dict(contexts=len(results), file_paths_removed=summary['file_paths_removed'], canonical_input_trees_retained=True, validation_acceptance=False)))
