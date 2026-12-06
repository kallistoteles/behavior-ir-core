"""Lossless retirement of exactly two closed/reviewed helper102002 proof exports."""
import gzip
import hashlib
import json
import os
import resource
import stat
import sys
from pathlib import Path
R = Path('/data/repos/behavior-ir-core-033')
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
W = P / 'reclaim-helpers102001'
OLD = P / 'ascii-helpers102-proof002'
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, GateRunner37, allocation_check
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from phase_profile_logic import require_closed
from admission_native081 import checked_file
from admission_batch082 import run_guarded
from retention_io068 import sync_retained
NAMES = ['reclaim_helpers102.py', 'admission_native081.py', 'admission_batch082.py',
         'phase_profile_logic.py', 'retention_io068.py']
sha = lambda b: hashlib.sha256(b).hexdigest()


def authority():
    n = 'ascii-helpers102-proof002'
    receipt = read(E / n / 'receipt.json')
    after = read(E / (n + '-source-after.json'))
    require_closed(json.loads(receipt), json.loads(after), {0})
    stdout = read(E / n / 'stdout.txt')
    assert sha(stdout) == json.loads(receipt)['stdout_sha256']
    result = read(OLD / 'result.json')
    assert sha(result) == '04027d8d16156d8e8ca4e58767b69da96d4475203ed3da534ac053e19e638133'
    assert json.loads(stdout)['result_sha256'] == sha(result)
    j = json.loads(result)
    assert j['status'] == 'four_universal_helper_equations_fresh_kernel_checked'
    assert j['proof']['status'] == 'proved_for_declared_subject'
    assert j['proof']['literal_replay_control']['rejection_exit_code'] == 1
    assessment = read(E / 'ascii-helpers102-assessment002.json')
    reviewed = json.loads(assessment)
    assert reviewed['result']['sha256'] == sha(result)
    assert reviewed['independent_spec_actual_review'] is True
    assert reviewed['independent_standards_actual_review'] is True
    return j, dict(receipt_sha256=sha(receipt), source_after_sha256=sha(after),
                   stdout_sha256=sha(stdout), result_sha256=sha(result),
                   assessment_sha256=sha(assessment))


def forecast():
    a = select_allocation(F, 'phase75')
    allocation_check(a)
    p, d = select_profile(F, 'core-work10g5-data3808')
    g = GateRunner37(profile_path=p, expected_sha=d, allocation_path=a)
    g.control_paths = (F,)
    u, f = observe(g)
    
    # Three output archives (two originals + CRC control) are each capped at
    # 3.5MiB by RLIMIT_FSIZE. Metadata/source copies fit in the remaining256KiB.
    growth = dict(cache_growth=(10 * 1024**2 + 768 * 1024), temporary_growth=0,
                  evidence_growth=64 * 1024, data_growth=64 * 1024)
    admit(g.limits, u, f, **growth)
    return dict(usage=u, free=f, projection=growth)


def exact_raw(path, size, digest):
    b = read(path)
    if len(b) != size or sha(b) != digest:
        raise ValueError('ProofExportSourceMismatch')
    return b


def decoded_archive(path, size, digest):
    with gzip.open(path, 'rb') as stream:
        b = stream.read(size + 1)
        if len(b) != size or stream.read(1) != b'' or sha(b) != digest:
            raise ValueError('ProofExportArchiveMismatch')
    return b


def main():
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    for kind, bound in [(resource.RLIMIT_AS, 1024**3), (resource.RLIMIT_CPU, 180),
                        (resource.RLIMIT_FSIZE, (7 * 1024**2 // 2)), (resource.RLIMIT_CORE, 0)]:
        resource.setrlimit(kind, (bound, bound))
    if sys.argv[1:] == ['prepare']:
        assert not guarded(P / 'active-tree.json').exists()
        guarded(W).mkdir(mode=0o700, exist_ok=False)
        for n in NAMES:
            guarded(W / n).write_bytes(read(F / 'inputs' / n))
        captured = {n: sha(read(W / n)) for n in NAMES}
        guarded(W / 'source-before.json').write_text(json.dumps(captured) + '\n')
        sync_retained([*[W / n for n in NAMES], W / 'source-before.json'], [W, P])
        preflight = forecast()
        j, producer = authority()
        rows = []
        for relative, digest in [
                ('check/export-roots/stdout.txt', j['proof']['export_sha256']),
                ('check/wrong-root-proof.jsonl',
                 j['proof']['literal_replay_control']['wrong_proof_sha256'])]:
            path = guarded(OLD / relative)
            meta = path.lstat()
            assert stat.S_ISREG(meta.st_mode) and meta.st_uid == os.getuid()
            assert meta.st_nlink == 1 and 0 < meta.st_size <= 32 * 1024**2
            exact_raw(path, meta.st_size, digest)
            rows.append(dict(path=str(path), bytes=meta.st_size, sha256=digest,
                             device=meta.st_dev, inode=meta.st_ino,
                             mode=stat.S_IMODE(meta.st_mode), uid=meta.st_uid, gid=meta.st_gid,
                             atime_ns=meta.st_atime_ns, mtime_ns=meta.st_mtime_ns))
        assert len(rows) == 2 and rows[0]['bytes'] == rows[1]['bytes'] == 20327327
        plan = dict(source_hashes=captured, producer=producer, rows=rows,
                    preflight=preflight,
                    scope='Only two exact raw exports of the CLOSED0 and independently reviewed helper102002 proof. Complete gzip/metadata custody precedes retirement; restore exact raw bytes and metadata to their original paths before any historical raw-only consumer. No protected/historical parameter or Core source access.',
                    whole_product_complete=False)
        guarded(W / 'plan.json').write_text(json.dumps(plan, indent=2) + '\n')
        b = guarded(F / 'inputs/reclaim-helpers102-binding001.json')
        b.write_text(json.dumps(dict(plan_sha256=sha(read(W / 'plan.json')))) + '\n')
        sync_retained([W / 'plan.json', b], [W, b.parent])
        print(json.dumps(dict(prepared=True, preflight=preflight,
                              plan_sha256=sha(read(W / 'plan.json')))))
        return
    if sys.argv[1:] != ['run']:
        raise ValueError('ProofExportReclaimMode')
    binding = json.loads(read(F / 'inputs/reclaim-helpers102-binding001.json'))
    plan = json.loads(read(W / 'plan.json'))

    def sources():
        assert sha(read(W / 'plan.json')) == binding['plan_sha256']
        for n, digest in plan['source_hashes'].items():
            assert sha(read(W / n)) == sha(read(F / 'inputs' / n)) == digest
        assert authority()[1] == plan['producer']

    def action():
        preflight = forecast()
        # Real wrong-source guard must reject before any archive or retirement.
        first = plan['rows'][0]
        try:
            exact_raw(Path(first['path']), first['bytes'], '0' * 64)
        except ValueError as failure:
            assert str(failure) == 'ProofExportSourceMismatch'
        else:
            raise ValueError('WrongSourceGuardAccepted')
        rows = []
        for index, row in enumerate(plan['rows']):
            path = guarded(Path(row['path']))
            raw = exact_raw(path, row['bytes'], row['sha256'])
            archive = guarded(W / (str(index) + '.proof-export.gz'))
            with archive.open('xb') as stream:
                with gzip.GzipFile(filename='', mode='wb', fileobj=stream,
                                   mtime=0, compresslevel=6) as compressed:
                    compressed.write(raw)
            assert decoded_archive(archive, row['bytes'], row['sha256']) == raw
            rows.append(dict(row, archive=checked_file(archive, 32 * 1024**2)))
        assert sum(r['archive']['bytes'] for r in rows) + 65536 < sum(r['bytes'] for r in rows)
        # Discriminating corrupt-gzip control, with originals still present.
        mutant = guarded(W / 'corrupt-control.gz')
        payload = bytearray(read(Path(rows[0]['archive']['path'])))
        payload[-8] ^= 1
        mutant.write_bytes(payload)
        try:
            decoded_archive(mutant, rows[0]['bytes'], rows[0]['sha256'])
        except gzip.BadGzipFile as failure:
            assert str(failure).startswith('CRC check failed')
        else:
            raise ValueError('CorruptArchiveGuardAccepted')
        ledger = guarded(W / 'custody.json')
        ledger.write_text(json.dumps(dict(format='core038.closed-proof-export-custody102.v1',
            producer=plan['producer'], rows=rows,
            controls=dict(wrong_source_rejected=True, corrupt_archive_rejected=True,
                          corrupt_archive=checked_file(mutant), corrupt_offset=-8,
                          original_archive_sha256=rows[0]['archive']['sha256']),
            restore='Before historical raw-only consumers restore complete decoded bytes, mode/uid/gid/atime_ns/mtime_ns at each original path. Device/inode/nlink guard retirement only.',
            whole_product_complete=False), indent=2) + '\n')
        ledger_ref = checked_file(ledger)
        sync_retained([ledger, mutant, *[Path(r['archive']['path']) for r in rows]], [W, P])
        for row in rows:
            path = guarded(Path(row['path']))
            meta = path.lstat()
            assert (meta.st_dev, meta.st_ino, meta.st_size, stat.S_IMODE(meta.st_mode),
                    meta.st_uid, meta.st_gid, meta.st_nlink, meta.st_mtime_ns) == (
                    row['device'], row['inode'], row['bytes'], row['mode'],
                    row['uid'], row['gid'], 1, row['mtime_ns'])
            assert checked_file(ledger) == ledger_ref
            assert checked_file(Path(row['archive']['path']), 32 * 1024**2) == row['archive']
            assert decoded_archive(Path(row['archive']['path']), row['bytes'], row['sha256']) == exact_raw(path, row['bytes'], row['sha256'])
            path.unlink()
            sync_retained([], [path.parent])
        result = dict(status='closed_proof_exports_retired_losslessly', custody=ledger_ref,
                      controls=dict(wrong_source_rejected=True, corrupt_archive_rejected=True),
                      raw_bytes=sum(r['bytes'] for r in rows),
                      retained_archive_bytes=sum(r['archive']['bytes'] for r in rows),
                      preflight=preflight, scope=plan['scope'], whole_product_complete=False)
        guarded(W / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
        sync_retained([W / 'result.json'], [W])
        print(json.dumps(result))
    run_guarded(sources, action)


if __name__ == '__main__':
    main()

