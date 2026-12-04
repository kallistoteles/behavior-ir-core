"""Retire closed published checkout duplicates after complete durable mirroring."""
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import resource
import re
import stat
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, allocation_check
from run import select_allocation
from source_manifest import verify
from phase_profile_logic import require_closed
from retention_io068 import sync_retained
from publication073 import git

BASE = '5cb79c3e04bd81b1d63f3d1eb583ba44ae764495'
RUN = 'candidate079-closed-copies001'
STAGE = P / 'closed-published-copies079001'
SOURCE_RUNS = [
    'latency075-profile-build001', 'record075-projection-green001',
    'borrowed076-core-green001', 'borrowed076-red002',
    'borrowed076-red001', 'record075-projection-red001',
]
COPIES = [
    'value-domain-001/selected-roots-a5d15484ca3a3a9b504638e6b2a1f90686a72d823d5139ff80e3858c2e1ea827.jsonl.gz',
    'boundary-coverage-pilot-001/inputs.tar.xz',
    'native-typing-001/inputs.tar.xz',
    'reference-model-pilot-001/inputs.tar.xz',
    'admission-acquisition-073/diagnostics.tar.xz',
    'recovery-pilots-001/manifest.json.gz',
    'complete-original-endpoint-075/manifest.json.gz',
    'complete-original-endpoint-074/manifest.json.gz',
    'evaluation-dispatch-071/manifest.json.gz',
    'invocation-pilots-001/manifest.json.gz',
    'evaluation-typing-pilot-001/manifest.json.gz',
]
sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(path))


def safe(path):
    path = Path(path)
    if {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'cleanup126-rlibs'} & set(path.parts):
        raise ValueError('ProtectedClosedCopy')
    return guarded(path)


def exclusive_write(path, body):
    with safe(path).open('xb') as stream:
        stream.write(body)


def mirror(path, row):
    raw = read(safe(path))
    if (len(raw), sha(raw)) != (row['bytes'], row['sha256']):
        raise ValueError('ClosedCopyMirrorIdentity')
    return raw


def identity(info):
    return (info.st_dev, info.st_ino, info.st_nlink, stat.S_IMODE(info.st_mode),
            info.st_uid, info.st_gid, info.st_mtime_ns, info.st_size)


def main():
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (240, 240))
    resource.setrlimit(resource.RLIMIT_AS, (1024**3, 1024**3))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (32 * 1024**2, 32 * 1024**2))
    # This is the sole admitted cleanup child, not an external concurrent edit.
    fence = load(P / 'active-tree.json')
    assert fence['output'] == str(E / RUN) and fence['controller_pid'] == os.getppid()
    assert os.getpid() != 2217256 and os.getppid() != 2217256
    stage = safe(STAGE)
    stage.mkdir(mode=0o700)
    controller = read(Path(__file__))
    exclusive_write(stage / 'controller.py', controller)
    exclusive_write(stage / 'source-before.json', (json.dumps(dict(
        format='core038.closed-copy-source-before079.v1',
        controller_sha256=sha(controller), published_commit=BASE,
        admitted_run=RUN, cpu_seconds=240, address_space_bytes=1024**3,
        scope='Complete controller captured before allocation, source or Git setup; no retirement yet.',
        whole_product_complete=False), indent=2) + '\n').encode())
    sync_retained([stage / 'controller.py', stage / 'source-before.json'], [stage, P])
    allocation_check(select_allocation(F, 'phase55'))
    require_closed(load(E / 'candidate079-endpoint-build001/receipt.json'),
                   load(E / 'candidate079-endpoint-build001-source-after.json'), {0})
    assert git(['rev-parse', 'HEAD']).decode().strip() == BASE
    quality = load(E / 'current-native-quality-022.json')
    verify(R, E, quality['files_manifest'])
    baseline = load(E / 'current-native-quality-021.json')['files_manifest']['path']
    keep = {quality['files_manifest']['path'], baseline}
    sources = []
    closures = []
    for name in SOURCE_RUNS:
        subject_raw = read(E / (name + '-subject.json'))
        subject = json.loads(subject_raw)
        receipt_path = E / name / 'receipt.json'
        try:
            receipt_raw = read(receipt_path)
        except FileNotFoundError:
            with gzip.GzipFile(fileobj=io.BytesIO(read(receipt_path.with_suffix('.json.gz')))) as stream:
                receipt_raw = stream.read(32 * 1024**2 + 1)
            assert len(receipt_raw) <= 32 * 1024**2
        receipt = json.loads(receipt_raw)
        after_raw = read(E / (name + '-source-after.json'))
        require_closed(receipt, json.loads(after_raw), {0, 101})
        assert (len(subject_raw), sha(subject_raw)) == (
            receipt['source_subject_ref']['bytes'], receipt['source_subject_ref']['sha256'])
        ref = subject['files_manifest']
        assert ref['root_id'] == 'work' and re.fullmatch(r'source-inputs-[0-9a-f]{64}\.json', ref['path'])
        assert ref['path'] not in keep
        assert json.loads(after_raw)['manifest'] == {key: value for key, value in ref.items() if key != 'root_id'}
        assert receipt['source_subject_ref']['path'] == name + '-subject.json'
        assert receipt['source_subject_ref']['root_id'] == 'work'
        raw = read(safe(E / ref['path']))
        assert (len(raw), sha(raw)) == (ref['bytes'], ref['sha256'])
        sources.append(ref['path'])
        closures.append(dict(run=name, exit_code=receipt['exit_code'],
            receipt_sha256=sha(receipt_raw), source_after_sha256=sha(after_raw),
            original_classification_preserved=True))
    assert len(set(sources)) == 6
    selected = sources + COPIES
    assert len(set(selected)) == len(selected) == 17
    rows = []
    retained = []
    for relative in selected:
        path = safe(E / relative)
        assert E in path.parents and '..' not in Path(relative).parts
        info = path.lstat()
        assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1
        raw = read(path)
        assert raw == git(['show', BASE + ':' + str(path.relative_to(R))])
        target = stage / (sha(raw) + '.payload')
        if not safe(target).exists():
            exclusive_write(target, raw)
            retained.append(target)
        row = dict(path=str(path), private_copy=str(target), bytes=len(raw), sha256=sha(raw),
            device=info.st_dev, inode=info.st_ino, mode=stat.S_IMODE(info.st_mode),
            uid=info.st_uid, gid=info.st_gid, mtime_ns=info.st_mtime_ns, atime_ns=info.st_atime_ns,
            public_git_commit=BASE, public_git_path=str(path.relative_to(R)),
            qualification='Closed published checkout duplicate; exact full mirror and immutable Git equality. No historical outcome promoted.')
        assert mirror(target, row) == raw
        rows.append(row)
    # An actually corrupted private mirror must refuse before any unlink.
    bad = bytearray(read(Path(rows[0]['private_copy'])))
    bad[0] ^= 1
    invalid = stage / 'invalid-mirror-control.payload'
    exclusive_write(invalid, bad)
    try:
        mirror(invalid, rows[0])
    except ValueError as error:
        assert str(error) == 'ClosedCopyMirrorIdentity'
    else:
        raise AssertionError('AcceptedCorruptClosedMirror')
    plan = dict(format='core038.closed-published-copies079.v1', rows=rows,
        source_run_closures=closures, controller_sha256=sha(controller),
        corruption_control='Actual changed private payload rejected before any original unlink; full invalid payload retained.',
        restoration='Restore the complete recorded private_copy bytes or immutable public_git_commit:public_git_path to each original path; verify full bytes/SHA/mode/uid/gid and restore timestamps before historical raw-only consumers. These private payloads are complete originals, including original compressed bytes where applicable. Current quality021/022 inputs, current079 evidence, the076 baseline and protected artifacts are excluded.',
        scope='Custody/duplicate retirement only; prior proof and failure classifications remain unchanged. No semantic proof or product acceptance.',
        whole_product_complete=False)
    plan_raw = (json.dumps(plan, indent=2) + '\n').encode()
    public = E / 'closed-published-copies079-plan.json.gz'
    encoded = gzip.compress(plan_raw, compresslevel=1, mtime=0)
    assert gzip.decompress(encoded) == plan_raw
    note = ('Closed published checkout copies were retired after exact private/Git mirroring. '
            'Restore any missing original using closed-published-copies079-plan.json.gz before historical raw-only consumers. '
            'All original bytes and metadata remain available; historical outcomes are unchanged.\n').encode()
    notes = [parent / 'RESTORE-closed-copies079.md'
             for parent in sorted({Path(row['path']).parent for row in rows})]
    assert all(not safe(path).exists() for path in notes)
    # Outer288KiB admission includes256KiB for source/subject/receipt/closure and blocks.
    assert len(encoded) + len(note) * (1 + len(notes)) <= 32 * 1024
    exclusive_write(stage / 'plan.json', plan_raw)
    exclusive_write(public, encoded)
    exclusive_write(E / 'closed-published-copies079-RESTORE.md', note)
    for path in notes:
        exclusive_write(path, note)
    sync_retained([*retained, invalid, stage / 'controller.py', stage / 'source-before.json',
                   stage / 'plan.json', public, E / 'closed-published-copies079-RESTORE.md', *notes],
                  [stage, P, E, *{path.parent for path in notes}])
    removed = 0
    for row in rows:
        path = safe(row['path'])
        expected = (row['device'], row['inode'], 1, row['mode'], row['uid'], row['gid'],
                    row['mtime_ns'], row['bytes'])
        assert identity(path.lstat()) == expected
        assert read(path) == mirror(Path(row['private_copy']), row)
        assert identity(path.lstat()) == expected  # Recheck after complete hashing/reading.
        path.unlink()
        sync_retained([], [path.parent])
        removed += row['bytes']
    verify(R, E, quality['files_manifest'])
    result = dict(format=plan['format'], files=len(rows), full_original_bytes_retained=removed,
        public_metadata_regular_bytes_added=len(encoded) + len(note) * (1 + len(notes)),
        actual_net_data_regular_file_bytes_reclaimed=0,
        private_payload_bytes_retained=sum(safe(path).stat().st_size for path in retained),
        actual_corrupt_mirror_rejected=True, all_originals_match_immutable_git=True,
        current_native_inputs_unchanged=True, classifications_unchanged=True,
        whole_product_complete=False)
    for _ in range(8):
        result_raw = (json.dumps(result, indent=2) + '\n').encode()
        net = removed - result['public_metadata_regular_bytes_added'] - len(result_raw)
        if net == result['actual_net_data_regular_file_bytes_reclaimed']:
            break
        result['actual_net_data_regular_file_bytes_reclaimed'] = net
    else:
        raise ValueError('ClosedCopyAccountingFixpoint')
    output = E / 'closed-published-copies079-result.json'
    exclusive_write(output, result_raw)
    sync_retained([output, *notes], [E, *{path.parent for path in notes}])
    print(json.dumps(result))


if __name__ == '__main__':
    main()
