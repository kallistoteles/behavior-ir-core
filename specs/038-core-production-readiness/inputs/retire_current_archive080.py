"""Relocate one closed079 archive checkout; retain complete private/Git originals."""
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


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def matching(row, path):
    raw = read(guarded(path))
    if (len(raw), sha(raw)) != (row['bytes'], row['sha256']):
        raise ValueError('ClosedArchive080Identity')
    return raw


def main():
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (180, 180))
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    stage = guarded(P / 'closed-current079-archive080001')
    stage.mkdir(mode=0o700, exist_ok=False)
    controller = read(Path(__file__))
    guarded(stage / 'controller.py').write_bytes(controller)
    allocation = select_allocation(F, 'phase57')
    allocation_check(allocation)
    profile, profile_sha = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
    gate.control_paths = (F,)
    usage, free = observe(gate)
    growth = dict(cache_growth=4 * 1024**2, temporary_growth=0,
                  evidence_growth=16 * 1024, data_growth=16 * 1024)
    admit(gate.limits, usage, free, **growth)
    guarded(stage / 'preflight.json').write_text(json.dumps(dict(usage=usage,
        free=free, prospective_growth=growth, controller_sha256=sha(controller))) + '\n')
    quality = json.loads(read(E / 'current-native-quality-022.json'))
    verify(R, E, quality['files_manifest'])
    closures = []
    for name in ['candidate079-retain-publish001', 'candidate079-public-check001']:
        receipt_raw = read(E / name / 'receipt.json')
        after_raw = read(E / (name + '-source-after.json'))
        require_closed(json.loads(receipt_raw), json.loads(after_raw), {0})
        for suffix, raw in [('receipt', receipt_raw), ('source-after', after_raw)]:
            guarded(stage / (name + '-' + suffix + '.json')).write_bytes(raw)
        closures.append(dict(run=name, receipt_sha256=sha(receipt_raw), source_after_sha256=sha(after_raw)))
    path = guarded(E / 'complete-original-endpoint-079/inputs.tar.xz')
    info = path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1
    raw = read(path)
    index = json.loads(read(path.parent / 'index.json'))
    assert (len(raw), sha(raw)) == (index['archive_bytes'], index['archive_sha256'])
    relative = str(path.relative_to(R))
    assert git(['show', BASE + ':' + relative]) == raw
    copy = guarded(P / 'candidate-retention079001/inputs.tar.xz')
    assert read(copy) == raw
    row = dict(path=str(path), copy=str(copy), bytes=len(raw), sha256=sha(raw),
        public_git_commit=BASE, public_git_path=relative,
        device=info.st_dev, inode=info.st_ino, mode=stat.S_IMODE(info.st_mode),
        uid=info.st_uid, gid=info.st_gid, mtime_ns=info.st_mtime_ns, atime_ns=info.st_atime_ns)
    wrong = guarded(stage / 'invalid-copy.payload')
    wrong.write_bytes(raw + b'\nchanged\n')
    try:
        matching(row, wrong)
    except ValueError as error:
        assert str(error) == 'ClosedArchive080Identity'
    else:
        raise ValueError('ClosedArchive080ControlAccepted')
    plan = dict(format='core038.closed-current079-archive080.v1', row=row, closures=closures,
        corrupt_copy_rejected_before_unlink=True,
        restoration='Before candidate_public_check079.py or any other raw079 archive consumer, restore the complete original inputs.tar.xz from row.copy or public_git_commit:public_git_path, verify full size/SHA and restore mode/uid/gid/timestamps. Do not rebuild it from surviving partial files. Native954/a11f manifests, quality022,079 index/manifest/report and all raw source remain present. Future publication must retain the unchanged existing Git blob rather than stage this qualified local absence as deletion.',
        whole_product_complete=False)
    body = (json.dumps(plan, indent=2) + '\n').encode()
    private_plan = guarded(stage / 'plan.json')
    private_plan.write_bytes(body)
    public = guarded(E / 'closed-current079-archive080-plan.json')
    with public.open('xb') as out:
        out.write(body)
    note = guarded(E / 'complete-original-endpoint-079/RESTORE-archive080.md')
    with note.open('x') as out:
        out.write('# Closed079 archive checkout\n\n' + plan['restoration'] + '\n\nFull metadata: ../closed-current079-archive080-plan.json. Immutable published archive: https://github.com/kallistoteles/behavior-ir-core/blob/' + BASE + '/' + relative + '\n')
    sync_retained([stage / 'controller.py', stage / 'preflight.json', private_plan, public, note,
        wrong, copy, *[stage / (name + '-' + suffix + '.json') for name in
        ['candidate079-retain-publish001', 'candidate079-public-check001'] for suffix in ['receipt', 'source-after']]], [stage, E, path.parent])
    now = path.lstat()
    assert (now.st_dev, now.st_ino, now.st_nlink, now.st_size, stat.S_IMODE(now.st_mode),
        now.st_uid, now.st_gid, now.st_mtime_ns) == (row['device'], row['inode'], 1, row['bytes'],
        row['mode'], row['uid'], row['gid'], row['mtime_ns'])
    assert read(path) == matching(row, copy)
    path.unlink()
    sync_retained([], [path.parent])
    verify(R, E, quality['files_manifest'])
    report = dict(format=plan['format'], files=1, gross_data_regular_bytes=len(raw),
        complete_private_and_published_originals_preserved=True,
        global_net_saving_claim=False, restoration_plan=str(public),
        scope='Closed published archive checkout only. New controller/plan/closure/control storage is separate; all prior result/failure evidence remains complete.',
        whole_product_complete=False)
    target = guarded(E / 'closed-current079-archive080-result.json')
    with target.open('x') as out:
        out.write(json.dumps(report, indent=2) + '\n')
    sync_retained([target], [E])
    print(json.dumps(report))


if __name__ == '__main__':
    main()
