"""Preserve every failed compiler artifact byte before retiring raw cache files."""
import hashlib
import json
import lzma
import os
from pathlib import Path
import resource
import stat
import sys
import tarfile

R = Path(__file__).absolute().parents[3]
F = R / 'specs/038-core-production-readiness'
E = F / 'evidence'
P = Path('/var/tmp/behavior-ir-core036-v2/w039')
WORK = P / 'typing-target/x86_64-unknown-linux-gnu/debug/build/behavior-core/c27209ba30f9e0e1/out'
sys.path[:0] = [str(R / 'experiments/kernel037'), str(F / 'inputs')]
from runner import read, guarded, GateRunner37, allocation_check
from run import select_profile, select_allocation
from guarded_storage079 import observe, admit
from guarded_inventory076 import walk_regular_files
from phase_profile_logic import require_closed
from retention_io068 import sync_retained


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def write_transport(path, rows):
    with guarded(path).open('xb') as output:
        with lzma.LZMAFile(output, 'w', preset=6) as compressed:
            with tarfile.open(fileobj=compressed, mode='w|', format=tarfile.PAX_FORMAT) as archive:
                for row in rows:
                    item = tarfile.TarInfo(row['relative'])
                    item.size, item.mode, item.uid, item.gid = row['bytes'], row['mode'], row['uid'], row['gid']
                    item.mtime = row['mtime_ns'] // 10**9
                    with guarded(Path(row['path'])).open('rb') as source:
                        archive.addfile(item, source)


def verify_transport(path, rows, *, compare_originals):
    expected = {row['relative']: row for row in rows}
    seen = set()
    with tarfile.open(guarded(path), 'r|xz') as archive:
        for member in archive:
            if member.name not in expected or member.name in seen or not member.isfile():
                raise ValueError('FailedCompilerArchiveDomain')
            row = expected[member.name]
            if member.size != row['bytes']:
                raise ValueError('FailedCompilerArchiveSize')
            stream = archive.extractfile(member)
            assert stream is not None
            original = guarded(Path(row['path'])).open('rb') if compare_originals else None
            digest = hashlib.sha256()
            total = 0
            try:
                while True:
                    block = stream.read(65536)
                    if not block:
                        break
                    total += len(block)
                    if total > 32 * 1024**2:
                        raise ValueError('FailedCompilerMemberBound')
                    digest.update(block)
                    if original is not None and original.read(len(block)) != block:
                        raise ValueError('FailedCompilerArchiveBytes')
                if original is not None and original.read(1):
                    raise ValueError('FailedCompilerArchiveTrailing')
            finally:
                if original is not None:
                    original.close()
            if (total, digest.hexdigest()) != (row['bytes'], row['sha256']):
                raise ValueError('FailedCompilerArchiveIdentity')
            seen.add(member.name)
    if seen != set(expected):
        raise ValueError('FailedCompilerArchiveMissing')


def main():
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (240, 240))
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (16 * 1024**2, 16 * 1024**2))
    stage = guarded(P / 'failed-graph083-preservation001')
    stage.mkdir(mode=0o700, exist_ok=False)
    guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
    allocation = select_allocation(F, 'phase59')
    allocation_check(allocation)
    profile, digest = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=digest, allocation_path=allocation)
    gate.control_paths = (F,)
    usage, free = observe(gate)
    growth = dict(cache_growth=512 * 1024, temporary_growth=32 * 1024**2,
                  evidence_growth=24 * 1024, data_growth=24 * 1024)
    admit(gate.limits, usage, free, **growth)
    guarded(stage / 'preflight.json').write_text(json.dumps(dict(usage=usage, free=free, projection=growth)) + '\n')
    receipt=json.loads(read(E / 'graph083-references002/receipt.json'))
    after=json.loads(read(E / 'graph083-references002-source-after.json'))
    assert type(receipt['exit_code']) is int and receipt['exit_code']==1
    assert receipt['stop_reason']=='CacheGrowthLimit' and receipt['group_empty'] is True and receipt['tree_empty'] is True and receipt['leftovers_killed'] is False
    assert after['source_unchanged'] is True and after['error'] is None
    failed_work=P / 'typing-extractions/graph083references002'
    command=json.loads(read(failed_work / 'charon.command.json'))
    assert command['exit_code']==101 and b'signal: 25' in read(failed_work / 'charon.stderr.txt')
    assert str(WORK).encode() in read(failed_work / 'charon.stderr.txt')
    rows = []
    for path in walk_regular_files(WORK):
        relative = str(path.relative_to(WORK))
        info = path.lstat()
        assert stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == os.getuid()
        raw = read(path)
        rows.append(dict(path=str(path), relative=relative, bytes=len(raw), sha256=sha(raw),
            device=info.st_dev, inode=info.st_ino, mode=stat.S_IMODE(info.st_mode), uid=info.st_uid,
            gid=info.st_gid, mtime_ns=info.st_mtime_ns, atime_ns=info.st_atime_ns))
    assert rows and sum(row['bytes'] for row in rows) <= 80 * 1024**2
    temporary = guarded(P / 'tmp/failed-graph083-preservation001.tar.xz')
    write_transport(temporary, rows)
    assert temporary.stat().st_size <= 16 * 1024**2
    verify_transport(temporary, rows, compare_originals=True)
    # A complete altered member must fail before any original is unlinked.
    corrupt = guarded(P / 'tmp/failed-graph083-corrupt001.tar.xz')
    with tarfile.open(corrupt, 'w:xz') as archive:
        import io
        member = tarfile.TarInfo(rows[0]['relative'])
        member.size = 7
        archive.addfile(member, io.BytesIO(b'changed'))
    try:
        verify_transport(corrupt, [rows[0]], compare_originals=True)
    except ValueError:
        pass
    else:
        raise ValueError('FailedCompilerCorruptionAccepted')
    final = guarded(stage / 'complete.tar.xz')
    plan = dict(format='core038.failed-graph083-preservation.v1', rows=rows,
        temporary_transport=str(temporary), transport=str(final),
        transport_bytes=temporary.stat().st_size, transport_sha256=sha(read(temporary)),
        complete_byte_roundtrip=True, corrupt_member_rejected_before_unlink=True,
        restoration='Restore complete raw members from complete.tar.xz (or temporary_transport if interrupted before move), verify every size/SHA and metadata BEFORE historical raw-only compiler-artifact consumers. The archive is a complete copy of FAILED partial artifacts, not a successful library. Sources, input plans and command/output logs remain raw.',
        whole_product_complete=False)
    body = (json.dumps(plan, indent=2) + '\n').encode()
    guarded(stage / 'plan.json').write_bytes(body)
    public = guarded(E / 'failed-graph083-preservation001.json')
    with public.open('xb') as output:
        output.write(body)
    sync_retained([stage / 'controller.py', stage / 'preflight.json', stage / 'plan.json',
                   temporary, corrupt, public], [stage, P / 'tmp', E])
    for row in rows:
        path = guarded(Path(row['path']))
        info = path.lstat()
        assert (info.st_dev, info.st_ino, info.st_nlink, info.st_size, stat.S_IMODE(info.st_mode),
            info.st_uid, info.st_gid, info.st_mtime_ns) == (row['device'], row['inode'], 1, row['bytes'],
            row['mode'], row['uid'], row['gid'], row['mtime_ns'])
        assert sha(read(path)) == row['sha256']
        path.unlink()
    sync_retained([], list({Path(row['path']).parent for row in rows}))
    os.replace(temporary, final)
    verify_transport(final, rows, compare_originals=False)
    sync_retained([final], [stage, P / 'tmp'])
    print(json.dumps(dict(files=len(rows), gross_raw_bytes_retired=sum(row['bytes'] for row in rows),
                          complete_archive_bytes=final.stat().st_size, failed_status_preserved=True)))


if __name__ == '__main__':
    main()
