"""Preserve complete closed linker-smoke executables before raw cache retirement."""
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
from retention_io068 import sync_retained


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (180, 180))
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (48 * 1024**2, 48 * 1024**2))
    stage = guarded(P / 'closed-native-outputs083001')
    stage.mkdir(mode=0o700, exist_ok=False)
    controller = read(Path(__file__))
    guarded(stage / 'controller.py').write_bytes(controller)
    allocation = select_allocation(F, 'phase58')
    allocation_check(allocation)
    profile, profile_sha = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
    gate.control_paths = (F,)
    usage, free = observe(gate)
    growth = dict(cache_growth=24 * 1024**2, temporary_growth=0,
                  evidence_growth=16 * 1024, data_growth=16 * 1024)
    admit(gate.limits, usage, free, **growth)
    guarded(stage / 'preflight.json').write_text(json.dumps(dict(usage=usage,
        free=free, prospective_growth=growth, controller_sha256=sha(controller))) + '\n')
    quality = json.loads(read(E / 'current-native-quality-022.json'))
    verify(R, E, quality['files_manifest'])
    rows, payloads, closures = [], {}, []
    for name in ['admission081-native003', 'admission082-validation002']:
        receipt_raw = read(E / name / 'receipt.json')
        after_raw = read(E / (name + '-source-after.json'))
        require_closed(json.loads(receipt_raw), json.loads(after_raw), {0})
        closures.append(dict(run=name, receipt_sha256=sha(receipt_raw), source_after_sha256=sha(after_raw)))
    old = P / 'admission-native081003'
    current = P / 'admission082-validation003'
    targets = [(old / (label + '-probe.stdout.txt'), old / (label + '-probe.command.json'), 'stream')
               for label in ['baseline', 'candidate', 'mutant']]
    targets += [(current / (label + '.exe'), current / (label + '-build.command.json'), 'elf')
                for label in ['positive-tests', 'body-omission-tests', 'baseline', 'candidate', 'mutant']]
    assert len(targets) == 8
    for path, producer_path, kind in targets:
        producer_raw = read(producer_path)
        producer = json.loads(producer_raw)
        assert producer['exit_code'] == 0
        path = guarded(path)
        info = path.lstat()
        assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1
        raw = read(path)
        assert len(raw) <= 32 * 1024**2
        if kind == 'stream':
            assert producer['stdout']['path'] == str(path)
            assert (producer['stdout']['bytes'], producer['stdout']['sha256']) == (len(raw), sha(raw))
        else:
            assert raw.startswith(b'\x7fELF') and producer['argv'][-2:] == ['-o', str(path)]
        checksum = sha(raw)
        archive = guarded(stage / (checksum + '.payload.gz'))
        if checksum not in payloads:
            encoded = gzip.compress(raw, compresslevel=1, mtime=0)
            assert sum(row['bytes'] for row in payloads.values()) + len(encoded) <= 22 * 1024**2
            with archive.open('xb') as out:
                out.write(encoded)
            payloads[checksum] = dict(path=str(archive), bytes=len(encoded), sha256=sha(encoded))
        encoded = read(archive)
        assert (len(encoded), sha(encoded)) == (payloads[checksum]['bytes'], payloads[checksum]['sha256'])
        assert gzip.decompress(encoded) == raw
        rows.append(dict(path=str(path), kind=kind, gzip=payloads[checksum], bytes=len(raw), sha256=checksum,
            device=info.st_dev, inode=info.st_ino, mode=stat.S_IMODE(info.st_mode), uid=info.st_uid,
            gid=info.st_gid, mtime_ns=info.st_mtime_ns, atime_ns=info.st_atime_ns,
            producer_path=str(producer_path), producer_sha256=sha(producer_raw)))
    # A complete altered transport must fail before any original is unlinked.
    corrupt = gzip.compress(read(Path(rows[0]['path'])) + b'changed', compresslevel=1, mtime=0)
    guarded(stage / 'corrupt-control.payload.gz').write_bytes(corrupt)
    assert sha(gzip.decompress(corrupt)) != rows[0]['sha256']
    plan = dict(format='core038.closed-native-outputs083.v1', rows=rows, closures=closures,
        payloads=list(payloads.values()), complete_byte_roundtrips=True,
        changed_payload_rejected_before_unlink=True,
        restoration='Restore each complete original raw stream/ELF from its gzip transport, verify full bytes/SHA and restore mode/uid/gid/timestamps BEFORE historical raw-only consumers. These are closed081 streams and082 validation-only binaries, not protected libraries or release binaries. The historical082 driver reads the original081 baseline stream, so restore it before that consumer. Current082 raw streams and all Core libraries remain raw. Every original byte remains retained; historical outcome classifications are unchanged.',
        whole_product_complete=False)
    body = (json.dumps(plan, indent=2) + '\n').encode()
    private = guarded(stage / 'plan.json')
    private.write_bytes(body)
    public = guarded(E / 'closed-native-outputs083-plan.json')
    with public.open('xb') as out:
        out.write(body)
    sync_retained([stage / 'controller.py', stage / 'preflight.json', stage / 'corrupt-control.payload.gz',
        private, public, *[Path(row['path']) for row in payloads.values()]], [stage, E])
    for row in rows:
        path = guarded(Path(row['path']))
        info = path.lstat()
        assert (info.st_dev, info.st_ino, info.st_nlink, info.st_size, stat.S_IMODE(info.st_mode),
            info.st_uid, info.st_gid, info.st_mtime_ns) == (row['device'], row['inode'], 1, row['bytes'],
            row['mode'], row['uid'], row['gid'], row['mtime_ns'])
        raw = read(path)
        assert (len(raw), sha(raw)) == (row['bytes'], row['sha256'])
        assert gzip.decompress(read(Path(row['gzip']['path']))) == raw
        path.unlink()
    sync_retained([], [Path(row['path']).parent for row in rows])
    verify(R, E, quality['files_manifest'])
    report = dict(format=plan['format'], files=len(rows), unique_full_payloads=len(payloads),
        gross_raw_cache_bytes_retired=sum(row['bytes'] for row in rows),
        retained_payload_bytes=sum(row['bytes'] for row in payloads.values()),
        scope='Gross retired closed stream/validation-binary bytes; new controller/plan/negative-control bytes are separate. Complete transports/metadata retained; no global net-space claim.',
        whole_product_complete=False)
    target = guarded(E / 'closed-native-outputs083-result.json')
    with target.open('x') as out:
        out.write(json.dumps(report, indent=2) + '\n')
    sync_retained([target], [E])
    print(json.dumps(report))


if __name__ == '__main__':
    main()
