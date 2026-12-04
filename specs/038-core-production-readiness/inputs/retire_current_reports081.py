"""Preserve full closed079 report/manifest originals before Data relocation."""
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
from phase_profile_logic import require_closed
from source_manifest import verify
from publication079 import git
from retention_io068 import sync_retained

BASE = '03fd11e266e870fc3a9a3ece7fdb355c580de28c'
sha = lambda raw: hashlib.sha256(raw).hexdigest()


def copy_bytes(row, path):
    raw = read(guarded(path))
    if (len(raw), sha(raw)) != (row['bytes'], row['sha256']):
        raise ValueError('Baseline079CopyIdentity')
    return raw


def main():
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (180, 180))
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    stage = guarded(P / 'closed-baseline079-081001')
    stage.mkdir(mode=0o700, exist_ok=False)
    source = read(Path(__file__))
    guarded(stage / 'controller.py').write_bytes(source)
    guarded(stage / 'source-before.json').write_text(json.dumps(dict(
        controller_sha256=sha(source), base=BASE, scope='Before allocation, profile, source or Git setup; no unlink.')) + '\n')
    allocation = select_allocation(F, 'phase58')
    allocation_check(allocation)
    profile, profile_sha = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
    gate.control_paths = (F,)
    usage, free = observe(gate)
    projection = dict(cache_growth=3 * 1024**2, temporary_growth=0,
                      evidence_growth=16 * 1024, data_growth=16 * 1024)
    admit(gate.limits, usage, free, **projection)
    guarded(stage / 'preflight.json').write_text(json.dumps(dict(
        usage=usage, free=free, prospective_growth=projection, profile_sha256=profile_sha)) + '\n')
    quality = json.loads(read(E / 'current-native-quality-022.json'))
    verify(R, E, quality['files_manifest'])
    closures = []
    for run in ['candidate079-retain-publish001', 'candidate079-public-check001']:
        # A previously qualified checkout duplicate may be absent. Read its
        # complete immutable published original rather than an invented status.
        receipt_raw = git(['show', BASE + ':' + str((E / run / 'receipt.json').relative_to(R))])
        after_raw = git(['show', BASE + ':' + str((E / (run + '-source-after.json')).relative_to(R))])
        require_closed(json.loads(receipt_raw), json.loads(after_raw), {0})
        for suffix, body in [('receipt', receipt_raw), ('source-after', after_raw)]:
            guarded(stage / (run + '-' + suffix + '.json')).write_bytes(body)
        closures.append(dict(run=run, receipt_sha256=sha(receipt_raw), source_after_sha256=sha(after_raw)))
    rows = []
    for relative in ['complete-original-endpoint-079.json', 'complete-original-endpoint-079/manifest.json.gz']:
        path = guarded(E / relative)
        info = path.lstat()
        assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1
        raw = read(path)
        public_path = str(path.relative_to(R))
        assert raw == git(['show', BASE + ':' + public_path])
        copy = guarded(stage / (str(len(rows)) + '.payload'))
        with copy.open('xb') as stream:
            stream.write(raw)
        rows.append(dict(path=str(path), copy=str(copy), bytes=len(raw), sha256=sha(raw),
            public_git_path=public_path, device=info.st_dev, inode=info.st_ino,
            mode=stat.S_IMODE(info.st_mode), uid=info.st_uid, gid=info.st_gid,
            mtime_ns=info.st_mtime_ns, atime_ns=info.st_atime_ns))
        assert copy_bytes(rows[-1], copy) == raw
    wrong = guarded(stage / 'invalid-copy.payload')
    wrong.write_bytes(read(Path(rows[0]['copy'])) + b'\nchanged\n')
    try:
        copy_bytes(rows[0], wrong)
    except ValueError as error:
        assert str(error) == 'Baseline079CopyIdentity'
    else:
        raise ValueError('Baseline079ControlAccepted')
    plan = dict(format='core038.closed-baseline079-081.v1', base=BASE, rows=rows,
        closures=closures, corrupt_copy_rejected_before_unlink=True,
        restoration='Restore complete raw/compressed original bytes from copy or immutable BASE:public_git_path, verify full size/SHA, then restore mode/uid/gid/timestamps BEFORE any 079 raw-only retainer/comparer/public checker. Current079 report, manifest and archive paths require restoration before their consumers; Native954 and quality022 remain present.',
        whole_product_complete=False)
    body = (json.dumps(plan, indent=2) + '\n').encode()
    guarded(stage / 'plan.json').write_bytes(body)
    public = guarded(E / 'closed-baseline079-081-plan.json.gz')
    with public.open('xb') as stream:
        stream.write(gzip.compress(body, compresslevel=1, mtime=0))
    note = guarded(E / 'RESTORE-baseline079-081.md')
    note.write_text('# Closed079 report/manifest checkout copies\n\n' + plan['restoration'] + '\n\nFull metadata: closed-baseline079-081-plan.json.gz. Complete raw copies: ' + str(stage) + '. This is gross Data-volume relocation to already published/private originals, not a global net-space claim.\n')
    sync_retained([stage / 'controller.py', stage / 'source-before.json', stage / 'preflight.json',
        stage / 'plan.json', wrong, public, note, *[Path(row['copy']) for row in rows]], [stage, E])
    for row in rows:
        path = guarded(Path(row['path']))
        info = path.lstat()
        assert (info.st_dev, info.st_ino, info.st_nlink, stat.S_IMODE(info.st_mode), info.st_uid,
            info.st_gid, info.st_mtime_ns, info.st_size) == (row['device'], row['inode'], 1, row['mode'],
            row['uid'], row['gid'], row['mtime_ns'], row['bytes'])
        assert read(path) == copy_bytes(row, Path(row['copy']))
        path.unlink()
    sync_retained([], [E, E / 'complete-original-endpoint-079'])
    verify(R, E, quality['files_manifest'])
    report = dict(format=plan['format'], files=2,
        retired_data_regular_bytes=sum(row['bytes'] for row in rows), full_originals_retained=True,
        full_metadata_plan=str(public), global_net_saving_claim=False,
        scope='Gross old checkout bytes; new controller/plan/closure/control/report storage is separate.',
        whole_product_complete=False)
    target = guarded(E / 'closed-baseline079-081-result.json')
    with target.open('x') as stream:
        stream.write(json.dumps(report, indent=2) + '\n')
    sync_retained([target], [E])
    print(json.dumps(report))


if __name__ == '__main__':
    main()
