"""Evacuate exact closed published checkout duplicates; no pre-unlink Data writes."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import resource
import stat
import sys

R = Path('/data/repos/behavior-ir-core-033')
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
S = P / 'space-repair082002'
BASE = '5bc8389a6222ced8d510e0cc8b33fd3819b960ef'
sys.path[:0] = [str(S), str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, GateRunner37, allocation_check
from run import select_profile, select_allocation
from guarded_storage079 import observe
from phase_profile_logic import require_closed
from publication081 import git
from reclaim_policy import admit_readonly_reclaim
from retire_baseline076_080 import copy_bytes
from retention_io068 import sync_retained


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (180, 180))
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    source = read(Path(__file__))
    guarded(S / 'controller-before.py').write_bytes(source)
    allocation = select_allocation(F, 'phase58')
    allocation_check(allocation)
    path, digest = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=path, expected_sha=digest, allocation_path=allocation)
    gate.control_paths = (F,)
    usage, free = observe(gate)
    runs = [('admission080-' + suffix, 1) for suffix in
        ['optimized001', 'cleanup001', 'outline001', 'stack001', 'stack002',
         'expr001', 'expr002', 'combined001']]
    runs += [('admission081-combined001', 1), ('admission081-native001', 1),
             ('admission081-native002', 1), ('admission081-native003', 0)]
    paths = [E / ('source-inputs-' + digest + '.json') for digest in
        ['5e3d2d7044a43ce756ce7f5a9193e4332584770b76dba1b58921b6f3adfb4d14',
         'ade3e04337bc36f7eb43e862554e5eb4aec024cfe678120bd6440dbbc82c5f8a']]
    closures = []
    for run, code in runs:
        receipt_raw = read(E / run / 'receipt.json')
        after_raw = read(E / (run + '-source-after.json'))
        require_closed(json.loads(receipt_raw), json.loads(after_raw), {code})
        for suffix, raw in [('receipt', receipt_raw), ('source-after', after_raw)]:
            guarded(S / (run + '-' + suffix + '.json')).write_bytes(raw)
        closures.append(dict(run=run, receipt_sha256=sha(receipt_raw), source_after_sha256=sha(after_raw)))
        directory = guarded(E / run / 'source-context')
        with os.scandir(directory) as entries:
            for entry in entries:
                # Reject protected names before any entry metadata access.
                if entry.name in {'parameters.bin', 'compression_prover_key.bin',
                                   'feature-before038.json', 'core.mir'}:
                    continue
                child = guarded(directory / entry.name)
                info = child.lstat()
                if stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
                    paths.append(child)
    assert len(set(paths)) == len(paths) and len(paths) < 200
    rows = []
    for path in paths:
        path = guarded(path)
        info = path.lstat()
        assert stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.getuid()
        assert info.st_size <= 32 * 1024**2
        rows.append(dict(path=str(path), bytes=info.st_size, device=info.st_dev, inode=info.st_ino,
            mode=stat.S_IMODE(info.st_mode), uid=info.st_uid, gid=info.st_gid,
            atime_ns=info.st_atime_ns, mtime_ns=info.st_mtime_ns,
            public_git_path=str(path.relative_to(R)), copy=str(S / (str(len(rows)) + '.payload'))))
    total = sum(row['bytes'] for row in rows)
    assert total < 4 * 1024**2
    growth = dict(cache_growth=8 * 1024**2, planned_reclaim=total,
                  post_reclaim_data_growth=64 * 1024)
    admit_readonly_reclaim(gate.limits, usage, free, **growth)
    guarded(S / 'preflight.json').write_text(json.dumps(dict(usage=usage, free=free,
        projection=growth, scope='Read/copy and qualified unlink only. No Data writes until original floor restored; no floor/cap amendment.')) + '\n')
    for row in rows:
        raw = read(Path(row['path']))
        assert len(raw) == row['bytes']
        assert raw == git(['show', BASE + ':' + row['public_git_path']])
        row['sha256'] = sha(raw)
        with guarded(Path(row['copy'])).open('xb') as output:
            output.write(raw)
        assert copy_bytes(row, Path(row['copy'])) == raw
    wrong = guarded(S / 'wrong-copy.payload')
    wrong.write_bytes(read(Path(rows[0]['copy'])) + b'changed')
    try:
        copy_bytes(rows[0], wrong)
    except ValueError:
        pass
    else:
        raise ValueError('CorruptPreservedCopyAccepted')
    plan = dict(format='core038.space-repair082.v1', base=BASE, rows=rows, closures=closures,
        corrupt_copy_rejected_before_unlink=True,
        restoration='Restore complete raw bytes from copy or BASE:public_git_path, verify full size/SHA and restore mode/uid/gid/timestamps BEFORE historical raw-only source-manifest/context consumers or old quality rederivation. Current954/a11f manifests and quality022 remain raw.',
        original_limits_unchanged=True, no_data_writes_before_qualified_unlink=True,
        scope='Closed published duplicate evacuation only, not a build admission or global net-space claim.',
        whole_product_complete=False)
    body = (json.dumps(plan, indent=2) + '\n').encode()
    guarded(S / 'plan.json').write_bytes(body)
    assert read(Path(__file__)) == source
    sync_retained([S / 'controller-before.py', S / 'repair.py', S / 'reclaim_policy.py',
        S / 'test_reclaim_policy.py', S / 'red.stderr.txt', S / 'green.stderr.txt',
        S / 'preflight.json', S / 'plan.json', wrong, *[Path(row['copy']) for row in rows]], [S])
    for row in rows:
        path = guarded(Path(row['path']))
        info = path.lstat()
        assert (info.st_dev, info.st_ino, info.st_size, info.st_nlink, stat.S_IMODE(info.st_mode),
                info.st_uid, info.st_gid, info.st_mtime_ns) == (row['device'], row['inode'],
                row['bytes'], 1, row['mode'], row['uid'], row['gid'], row['mtime_ns'])
        assert read(path) == copy_bytes(row, Path(row['copy']))
        path.unlink()
    sync_retained([], list({Path(row['path']).parent for row in rows}))
    info = os.statvfs(F)
    assert info.f_bavail * info.f_frsize - growth['post_reclaim_data_growth'] >= gate.limits['data_admission_bytes']
    public = guarded(E / 'space-repair082-plan.json.gz')
    with public.open('xb') as output:
        output.write(gzip.compress(body, compresslevel=1, mtime=0))
    note = guarded(E / 'RESTORE-space-repair082.md')
    note.write_text('# Closed published source-manifest/context copies\n\n' + plan['restoration'] +
        '\n\nComplete originals/metadata: ' + str(S) + '/plan.json and space-repair082-plan.json.gz. Gross Data checkout relocation only; no global net saving or proof authority.\n')
    report = dict(format=plan['format'], files=len(rows), retired_data_regular_bytes=total,
        full_originals_retained=True, data_floor_restored=True, original_limits_unchanged=True,
        global_net_saving_claim=False, whole_product_complete=False)
    target = guarded(E / 'space-repair082-result.json')
    with target.open('x') as output:
        output.write(json.dumps(report, indent=2) + '\n')
    sync_retained([public, note, target], [E])
    print(json.dumps(report))


if __name__ == '__main__':
    main()
