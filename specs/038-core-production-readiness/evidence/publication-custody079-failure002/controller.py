"""Keep complete closed Git originals while provisioning the atomic index write.

Six MiB of old checkout duplicates stay in durable private/Git custody. The
remaining selected originals are a temporary reserve and must be restored before
commit. This relocates Data bytes; it is not a global storage-saving claim.
"""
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
from publication_restore077 import restore_reserve
from source_manifest import verify

BASE = '5cb79c3e04bd81b1d63f3d1eb583ba44ae764495'
STAGE = P / 'publication-custody079002'
sha = lambda raw: hashlib.sha256(raw).hexdigest()
load = lambda path: json.loads(read(path))


def safe(path):
    path = Path(path)
    if {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'cleanup126-rlibs'} & set(path.parts):
        raise ValueError('ProtectedPublicationCustody')
    return guarded(path)


def identity(info):
    return (info.st_dev, info.st_ino, info.st_nlink, stat.S_IMODE(info.st_mode),
            info.st_uid, info.st_gid, info.st_mtime_ns, info.st_size)


def complete_copy(row, path=None):
    raw = read(safe(path or row['copy']))
    if (len(raw), sha(raw)) != (row['bytes'], row['sha256']):
        raise ValueError('PublicationCustodyCopyMismatch')
    return raw


def main():
    mode = sys.argv[1]
    assert mode in ['prepare', 'release-permanent', 'release-temporary', 'restore-temporary', 'check']
    assert not safe(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (240, 240))
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (32 * 1024**2, 32 * 1024**2))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    stage = safe(STAGE)
    source = read(Path(__file__))
    if mode == 'prepare':
        stage.mkdir(mode=0o700, exist_ok=False)
        safe(stage / 'controller.py').write_bytes(source)
        safe(stage / 'source-before.json').write_text(json.dumps(dict(
            controller_sha256=sha(source), base=BASE,
            scope='Before allocation, source/Git inspection or retirement.')) + '\n')
        sync_retained([stage / 'controller.py', stage / 'source-before.json'], [stage, P])
        allocation = select_allocation(F, 'phase56')
        allocation_check(allocation)
        profile, profile_sha = select_profile(F, 'data-reserve3824')
        gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
        gate.control_paths = (F, R / 'docs/production.md', R / 'scripts/check-boundary.sh',
            R / 'scripts/tests/test_check_boundary.sh', R / 'crates/behavior-cli/src/lib.rs',
            R / 'crates/behavior-cli/tests/cli_delivery.rs')
        usage, free = observe(gate)
        projection = dict(cache_growth=64 * 1024**2, temporary_growth=0,
                          evidence_growth=128 * 1024, data_growth=128 * 1024)
        admit(gate.limits, usage, free, **projection)
        safe(stage / 'preflight.json').write_text(json.dumps(dict(
            usage=usage, free=free, prospective_growth=projection, profile_sha256=profile_sha)) + '\n')
        assert git(['rev-parse', 'HEAD']).decode().strip() == BASE
        verify(R, E, load(E / 'current-native-quality-022.json')['files_manifest'])
        prefix = E.relative_to(R)
        candidates = []
        for raw in git(['ls-tree', '-r', '-l', '-z', BASE, '--', str(prefix)]).split(b'\0'):
            if not raw:
                continue
            header, name = raw.split(b'\t', 1)
            relative = Path(name.decode())
            if {'parameters.bin', 'compression_prover_key.bin', 'core.mir', 'cleanup126-rlibs'} & set(relative.parts):
                continue
            parts = relative.relative_to(prefix).parts
            fields = header.decode().split()
            if len(parts) >= 2 and fields[1] == 'blob' and int(fields[3]) <= 32 * 1024**2:
                candidates.append((int(fields[3]), str(relative), fields[2], parts[0]))
        rows, closures, total, permanent = [], {}, 0, 0
        for size, relative, blob, job in sorted(candidates, reverse=True):
            if total >= 24 * 1024**2 and total - permanent >= 18 * 1024**2:
                break
            if job not in closures:
                receipt_path = safe(E / job / 'receipt.json')
                try:
                    receipt_raw = read(receipt_path)
                except FileNotFoundError:
                    closures[job] = None
                    continue
                receipt = json.loads(receipt_raw)
                if receipt.get('tree_empty') is not True or receipt.get('group_empty') is not True:
                    closures[job] = None
                    continue
                # Resource/semantic failures remain failures; closure alone qualifies custody.
                copy = safe(stage / ('closure-' + job + '.json'))
                copy.write_bytes(receipt_raw)
                closures[job] = dict(receipt_sha256=sha(receipt_raw), full_private_copy=str(copy),
                                     exit_code=receipt.get('exit_code'), stop_reason=receipt.get('stop_reason'))
            if closures[job] is None:
                continue
            path = safe(R / relative)
            if not path.exists():
                continue
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_nlink != 1:
                continue
            raw = read(path)
            if len(raw) != size or raw != git(['cat-file', 'blob', blob]):
                continue
            copy = safe(stage / (str(len(rows)) + '.payload'))
            with copy.open('xb') as stream:
                stream.write(raw)
            assert read(copy) == raw and identity(path.lstat()) == identity(info)
            keep_retired = permanent < 6 * 1024**2
            row = dict(path=str(path), copy=str(copy), bytes=size, sha256=sha(raw), git_blob=blob,
                public_git_path=relative, job=job, permanent_checkout_retirement=keep_retired,
                device=info.st_dev, inode=info.st_ino, mode=stat.S_IMODE(info.st_mode),
                uid=info.st_uid, gid=info.st_gid, mtime_ns=info.st_mtime_ns, atime_ns=info.st_atime_ns,
                restore_stage=str(path.with_name(path.name + '.publication076-restore')))
            rows.append(row)
            total += size
            if keep_retired:
                permanent += size
        assert permanent >= 6 * 1024**2 and total - permanent >= 18 * 1024**2
        plan = dict(format='core038.publication-custody079.v1', base=BASE, rows=rows,
            closures={k: v for k, v in closures.items() if v is not None}, bytes=total,
            permanent_checkout_bytes=permanent, temporary_reserve_bytes=total - permanent,
            controller_sha256=sha(source), whole_product_complete=False,
            scope='Complete owned closed original files preserved privately and at immutable BASE. Permanent checkout retirement relocates Data bytes, not global storage savings. Temporary reserve originals must all be restored before commit; restore exact raw bytes/mode/owner/timestamps before historical raw-only consumers.')
        body = (json.dumps(plan, indent=2) + '\n').encode()
        safe(stage / 'plan.json').write_bytes(body)
        # Actual corrupt-copy control, before any unlink; retain the complete wrong fixture.
        wrong = safe(stage / 'invalid-copy.payload')
        wrong.write_bytes(complete_copy(rows[0]) + b'\nchanged\n')
        try:
            complete_copy(rows[0], wrong)
        except ValueError as error:
            assert str(error) == 'PublicationCustodyCopyMismatch'
        else:
            raise ValueError('PublicationCustodyControlAccepted')
        plan_copy = safe(E / 'publication-custody079-plan.json.gz')
        packed_plan = gzip.compress(body, compresslevel=1, mtime=0)
        assert len(packed_plan) + 8192 <= 128 * 1024
        vfs = os.statvfs(E)
        assert vfs.f_bavail * vfs.f_frsize - len(packed_plan) - 8192 >= 4009754624
        with plan_copy.open('xb') as stream:
            stream.write(packed_plan)
        note = safe(E / 'RESTORE-publication-custody079.md')
        note.write_text('# Closed079 publication custody\n\nFull raw originals and metadata are in publication-custody079-plan.json.gz and private stage ' + str(stage) + '. Every original also matches immutable Git ' + BASE + ' at public_git_path. No source or observation is replaced by a digest. Rows marked permanent_checkout_retirement may be absent from this checkout after release-permanent; they remain unchanged Git blobs in publication. Restore full copy bytes (or the immutable Git blob), check bytes/SHA, then restore mode/uid/gid/timestamps before historical raw-only consumers. Other rows are a temporary atomic-index reserve and must be restored before commit. The private release/restoration journals record actual progress. Closure permits custody of failed runs without promoting them. This is Data-volume relocation, not a global net-space claim.\n')
        sync_retained([stage / 'controller.py', stage / 'source-before.json', stage / 'plan.json', wrong,
            *[Path(row['copy']) for row in rows], *[Path(row['full_private_copy']) for row in plan['closures'].values()],
            plan_copy, note], [stage, E])
        print(json.dumps(dict(mode=mode, files=len(rows), full_original_bytes=total,
            permanent_checkout_bytes=permanent, temporary_reserve_bytes=total - permanent, corrupt_copy_rejected_before_unlink=True)))
        return
    assert read(stage / 'controller.py') == source
    plan = load(stage / 'plan.json')
    allocation_check(select_allocation(F, 'phase56'))
    if mode.startswith('release-'):
        permanent = mode == 'release-permanent'
        selected = [row for row in plan['rows'] if row['permanent_checkout_retirement'] is permanent]
        target = safe(stage / (mode + '.json'))
        assert not target.exists()
        for row in selected:
            path = safe(row['path'])
            info = path.lstat()
            assert identity(info) == (row['device'], row['inode'], 1, row['mode'], row['uid'], row['gid'], row['mtime_ns'], row['bytes'])
            assert read(path) == complete_copy(row)
            assert identity(path.lstat()) == identity(info)
            path.unlink()
        sync_retained([], list({Path(row['path']).parent for row in selected}))
        target.write_text(json.dumps(dict(files=len(selected), bytes=sum(row['bytes'] for row in selected),
            complete_private_originals_preserved=True, failures_promoted=False)) + '\n')
        sync_retained([target], [stage])
        print(read(target).decode())
    elif mode == 'restore-temporary':
        selected = [row for row in plan['rows'] if not row['permanent_checkout_retirement']]
        print(json.dumps(dict(restored=restore_reserve(selected, stage))))
    else:
        for row in plan['rows']:
            raw = complete_copy(row)
            path = safe(row['path'])
            if row['permanent_checkout_retirement']:
                assert not path.exists()
            else:
                assert read(path) == raw
        print(json.dumps(dict(full_custody_rechecked=True, temporary_originals_restored=True)))
    verify(R, E, load(E / 'current-native-quality-022.json')['files_manifest'])


if __name__ == '__main__':
    main()
