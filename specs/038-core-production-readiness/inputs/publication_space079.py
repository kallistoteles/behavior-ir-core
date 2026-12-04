"""Relocate four MiB of previously qualified closed checkout duplicates."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import resource
import stat
import sys

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, allocation_check, GateRunner37
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from retention_io068 import sync_retained
from publication078 import git
from source_manifest import verify

BASE = '5cb79c3e04bd81b1d63f3d1eb583ba44ae764495'
STAGE = P / 'publication-space079001'
sha = lambda raw: hashlib.sha256(raw).hexdigest()


def safe(path):
    path = Path(path)
    if {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'cleanup126-rlibs'} & set(path.parts):
        raise ValueError('ProtectedPublicationSpace')
    return guarded(path)


def identity(info):
    return (info.st_dev, info.st_ino, info.st_nlink, stat.S_IMODE(info.st_mode),
            info.st_uid, info.st_gid, info.st_mtime_ns, info.st_size)


def checked_copy(row, path=None):
    raw = read(safe(path or row['copy']))
    if (len(raw), sha(raw)) != (row['bytes'], row['sha256']):
        raise ValueError('PublicationSpaceCopyMismatch')
    return raw


def main():
    assert not safe(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (240, 240))
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (32 * 1024**2, 32 * 1024**2))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    stage = safe(STAGE)
    stage.mkdir(mode=0o700, exist_ok=False)
    source = read(Path(__file__))
    safe(stage / 'controller.py').write_bytes(source)
    safe(stage / 'source-before.json').write_text(json.dumps(dict(
        controller_sha256=sha(source), base=BASE, scope='Before allocation, source or Git setup; no unlink.')) + '\n')
    allocation = select_allocation(F, 'phase56')
    allocation_check(allocation)
    profile, profile_sha = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
    gate.control_paths = (F, R / 'docs/production.md', R / 'scripts/check-boundary.sh',
        R / 'scripts/tests/test_check_boundary.sh', R / 'crates/behavior-cli/src/lib.rs',
        R / 'crates/behavior-cli/tests/cli_delivery.rs')
    usage, free = observe(gate)
    projection = dict(cache_growth=4 * 1024**2, temporary_growth=0,
                      evidence_growth=64 * 1024, data_growth=64 * 1024)
    admit(gate.limits, usage, free, **projection)
    safe(stage / 'preflight.json').write_text(json.dumps(dict(
        usage=usage, free=free, prospective_growth=projection, profile_sha256=profile_sha)) + '\n')
    assert git(['rev-parse', 'HEAD']).decode().strip() == BASE
    quality = json.loads(read(E / 'current-native-quality-022.json'))
    verify(R, E, quality['files_manifest'])
    prior_raw = read(P / 'timing-index-reserve078001/plan.json')
    safe(stage / 'prior-qualified-plan.json').write_bytes(prior_raw)
    prior = json.loads(prior_raw)
    assert prior['base'] == '7bf7100d0373376ed91cb6c25377b5ff827eb6de'
    rows = []
    total = 0
    for old in prior['rows']:
        if total >= 4 * 1024**2:
            break
        path = safe(old['path'])
        if E not in path.parents or not path.exists():
            continue
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1:
            continue
        raw = read(path)
        if (len(raw), sha(raw)) != (old['bytes'], old['sha256']):
            continue
        assert raw == checked_copy(old) == git(['show', BASE + ':' + str(path.relative_to(R))])
        assert identity(path.lstat()) == identity(info)
        rows.append(dict(old, inode=info.st_ino, device=info.st_dev,
            mode=stat.S_IMODE(info.st_mode), uid=info.st_uid, gid=info.st_gid,
            mtime_ns=info.st_mtime_ns, atime_ns=info.st_atime_ns,
            public_git_path=str(path.relative_to(R))))
        total += len(raw)
    assert total >= 4 * 1024**2
    wrong = safe(stage / 'invalid-copy.payload')
    wrong.write_bytes(checked_copy(rows[0]) + b'\nchanged\n')
    try:
        checked_copy(rows[0], wrong)
    except ValueError as error:
        assert str(error) == 'PublicationSpaceCopyMismatch'
    else:
        raise ValueError('PublicationSpaceControlAccepted')
    plan = dict(format='core038.publication-space079.v1', base=BASE,
        prior_closed_qualification_sha256=sha(prior_raw), rows=rows, original_bytes=total,
        actual_corrupt_copy_rejected_before_unlink=True, controller_sha256=sha(source),
        scope='Complete existing private copies and immutable Git originals rechecked before retiring only old closed checkout duplicates. No global space saving claimed. Restore complete raw bytes and metadata before historical raw-only consumers; current Native/079 packets remain present.',
        whole_product_complete=False)
    body = (json.dumps(plan, indent=2) + '\n').encode()
    packed = gzip.compress(body, compresslevel=1, mtime=0)
    assert len(packed) + 8192 <= 64 * 1024
    safe(stage / 'plan.json').write_bytes(body)
    target = safe(E / 'publication-space079-plan.json.gz')
    with target.open('xb') as stream:
        stream.write(packed)
    note = safe(E / 'RESTORE-publication-space079.md')
    note.write_text('# Closed079 publication duplicates\n\nFull raw originals and mode/uid/gid/timestamps are indexed in publication-space079-plan.json.gz. Every selected file has a verified complete existing private copy and unchanged immutable Git ' + BASE + ' at public_git_path. After retirement, restore full copy or Git bytes, check complete size/SHA, then restore metadata before historical raw-only consumers. Old run failures remain failures. No protected files, current Native manifests, current079 packet or current build output is selected. This relocates Data bytes to already preserved copies, not a global storage saving. A separate public result records actual completed retirements; preparation alone is not removal.\n')
    sync_retained([stage / 'controller.py', stage / 'source-before.json', stage / 'prior-qualified-plan.json',
        stage / 'plan.json', wrong, target, note, *[Path(row['copy']) for row in rows]], [stage, E])
    retired = []
    for row in rows:
        path = safe(row['path'])
        info = path.lstat()
        assert identity(info) == (row['device'], row['inode'], 1, row['mode'], row['uid'], row['gid'], row['mtime_ns'], row['bytes'])
        assert read(path) == checked_copy(row)
        assert identity(path.lstat()) == identity(info)
        path.unlink()
        retired.append(row['public_git_path'])
        safe(stage / 'retirement-journal.json').write_text(json.dumps(dict(completed=retired)) + '\n')
    sync_retained([], list({Path(row['path']).parent for row in rows}))
    for row in rows:
        checked_copy(row)
        assert not safe(row['path']).exists()
    verify(R, E, quality['files_manifest'])
    result = dict(format='core038.publication-space-result079.v1', files=len(retired),
        retired_data_regular_bytes=total, all_complete_private_copies_rechecked=True,
        immutable_published_originals_preserved=True, global_net_saving_claim=False,
        scope='Gross old checkout regular bytes retired; public plan/note/controller/report allocation is separate. All historical raw-only consumers require restoration.',
        whole_product_complete=False)
    output = safe(E / 'publication-space079-result.json')
    with output.open('x') as stream:
        stream.write(json.dumps(result, indent=2) + '\n')
    sync_retained([output, stage / 'retirement-journal.json'], [stage, E])
    print(json.dumps(result))


if __name__ == '__main__':
    main()
