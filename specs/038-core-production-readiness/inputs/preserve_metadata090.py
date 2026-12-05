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
from retire_links085 import retire_checked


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
    stage = guarded(P / 'successful-metadata090-preservation001')
    stage.mkdir(mode=0o700, exist_ok=False)
    guarded(stage / 'controller.py').write_bytes(read(Path(__file__)))
    allocation = select_allocation(F, 'phase62')
    allocation_check(allocation)
    profile, digest = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=digest, allocation_path=allocation)
    gate.control_paths = (F,)
    usage, free = observe(gate)
    growth = dict(cache_growth=512 * 1024, temporary_growth=32 * 1024**2,
                  evidence_growth=24 * 1024, data_growth=24 * 1024)
    admit(gate.limits, usage, free, **growth)
    guarded(stage / 'preflight.json').write_text(json.dumps(dict(usage=usage, free=free, projection=growth)) + '\n')
    require_closed(json.loads(read(E/'admission089-stream001/receipt.json')),
                   json.loads(read(E/'admission089-stream001-source-after.json')),{1})
    producer=P/'typing-extractions/admission089stream001'
    command=json.loads(read(producer/'charon.command.json'))
    assert type(command['exit_code']) is int and command['exit_code']==0
    assert str(P/'source-candidates/admission089callbacks001/crates/behavior-core').encode() in read(producer/'charon.stderr.txt')
    environment=json.loads(read(producer/'analysis-environment.json'))
    assert environment['CARGO_TARGET_DIR']==str(P/'typing-target')
    closed=json.loads(read(E/'admission089-stream001/receipt.json'))
    from datetime import datetime
    start_ns=int(datetime.fromisoformat(closed['started_at_utc']).timestamp()*10**9)
    finish_ns=int(datetime.fromisoformat(closed['finished_at_utc']).timestamp()*10**9)
    rows = []
    for path in [guarded(WORK/'libbehavior_core-c27209ba30f9e0e1.rmeta'), guarded(WORK/'libbehavior_core-c27209ba30f9e0e1.rlib'), guarded(P/'typing-target/x86_64-unknown-linux-gnu/debug/libbehavior_core.rlib')]:
        relative = str(path.relative_to(P/'typing-target'))
        info = path.lstat()
        assert stat.S_ISREG(info.st_mode) and info.st_nlink in {1,2} and info.st_uid == os.getuid()
        assert start_ns <= info.st_mtime_ns <= finish_ns
        raw = read(path)
        rows.append(dict(path=str(path), relative=relative, bytes=len(raw), sha256=sha(raw),
            device=info.st_dev, inode=info.st_ino, links=info.st_nlink, mode=stat.S_IMODE(info.st_mode), uid=info.st_uid,
            gid=info.st_gid, mtime_ns=info.st_mtime_ns, atime_ns=info.st_atime_ns))
    groups={}
    for row in rows:groups.setdefault((row['device'],row['inode']),[]).append(row)
    assert len(groups)==2 and sorted(len(items) for items in groups.values())==[1,2]
    for items in groups.values():assert all(row['links']==len(items) for row in items)
    unique_bytes=sum(items[0]['bytes'] for items in groups.values())
    assert rows and sum(row['bytes'] for row in rows) <= 80 * 1024**2
    temporary = guarded(P / 'tmp/successful-metadata090-preservation001.tar.xz')
    write_transport(temporary, rows)
    assert temporary.stat().st_size <= 16 * 1024**2
    verify_transport(temporary, rows, compare_originals=True)
    # A complete altered member must fail before any original is unlinked.
    corrupt = guarded(P / 'tmp/successful-metadata090-corrupt001.tar.xz')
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
    plan = dict(unique_raw_bytes=unique_bytes, format='core038.successful-metadata090-preservation.v1', rows=rows,
        temporary_transport=str(temporary), transport=str(final),
        transport_bytes=temporary.stat().st_size, transport_sha256=sha(read(temporary)),
        complete_byte_roundtrip=True, corrupt_member_rejected_before_unlink=True,
        restoration='Restore the complete recorded089 rmeta and both rlib aliases and metadata from complete.tar.xz (or the temporary transport before move) before historical raw-only metadata consumers. This is the closed089 successful Charon compiler metadata, preserved fully; it is not a new proof or library acceptance. Future compilation may rebuild this reproducible cache. Recreate the recorded two-name library hardlink group before historical raw consumers; reserve worst-case restoration bytes first. Other compiler libraries, sources, plans, streams and protected3c remain untouched.',
        whole_product_complete=False)
    body = (json.dumps(plan, indent=2) + '\n').encode()
    guarded(stage / 'plan.json').write_bytes(body)
    public = guarded(E / 'successful-metadata090-preservation001.json')
    with public.open('xb') as output:
        output.write(body)
    sync_retained([stage / 'controller.py', stage / 'preflight.json', stage / 'plan.json',
                   temporary, corrupt, public], [stage, P / 'tmp', E])
    by_path={row['path']:row for row in rows}
    def check_path(raw_path):
        row=by_path[raw_path]
        path = guarded(Path(row['path']))
        info = path.lstat()
        assert (info.st_dev, info.st_ino, info.st_nlink, info.st_size, stat.S_IMODE(info.st_mode),
            info.st_uid, info.st_gid, info.st_mtime_ns) == (row['device'], row['inode'], row['links'], row['bytes'],
            row['mode'], row['uid'], row['gid'], row['mtime_ns'])
        assert sha(read(path)) == row['sha256']
    retire_checked([row['path'] for row in rows],check_path,lambda raw_path: guarded(Path(raw_path)).unlink())
    sync_retained([], list({Path(row['path']).parent for row in rows}))
    os.replace(temporary, final)
    verify_transport(final, rows, compare_originals=False)
    sync_retained([final], [stage, P / 'tmp'])
    print(json.dumps(dict(files=len(rows), gross_unique_inode_bytes_retired=unique_bytes,
                          complete_archive_bytes=final.stat().st_size, successful_charon_metadata_retained=True)))


if __name__ == '__main__':
    main()
