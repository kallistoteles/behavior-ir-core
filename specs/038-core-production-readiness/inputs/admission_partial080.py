"""Preserve the complete closed size-limited partial IR before retiring raw cache bytes."""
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
from admission_artifact080 import register, checked, CAP
from retention_io068 import sync_retained


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (180, 180))
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (48 * 1024**2, 48 * 1024**2))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    stage = guarded(P / 'admission080-partial-preservation001')
    stage.mkdir(mode=0o700, exist_ok=False)
    source = read(Path(__file__))
    guard_source = read(F / 'inputs/admission_artifact080.py')
    guarded(stage / 'controller.py').write_bytes(source)
    guarded(stage / 'artifact-guard-before.py').write_bytes(guard_source)
    allocation = select_allocation(F, 'phase57')
    allocation_check(allocation)
    profile, profile_sha = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
    gate.control_paths = (F,)
    usage, free = observe(gate)
    growth = dict(cache_growth=64 * 1024**2, temporary_growth=0,
                  evidence_growth=16 * 1024, data_growth=16 * 1024)
    admit(gate.limits, usage, free, **growth)
    guarded(stage / 'preflight.json').write_text(json.dumps(dict(usage=usage,
        free=free, prospective_growth=growth, controller_sha256=sha(source))) + '\n')
    quality = json.loads(read(E / 'current-native-quality-022.json'))
    verify(R, E, quality['files_manifest'])
    receipt_raw = read(E / 'admission080-combined001/receipt.json')
    after_raw = read(E / 'admission080-combined001-source-after.json')
    receipt, after = json.loads(receipt_raw), json.loads(after_raw)
    require_closed(receipt, after, {1})
    work = guarded(P / 'typing-extractions/admission080combined001')
    result_raw = read(work / 'result.json')
    outcome = json.loads(result_raw)
    assert outcome['charon_succeeded'] is False and outcome['artifact'] is None
    assert outcome['inspection_succeeded'] is False and outcome['aeneas_succeeded'] is False
    assert outcome['source_mode'] == 'isolated_candidate_not_production'
    assert outcome['projection_source_unchanged'] is True
    assert len(outcome['commands']) == 1
    command = outcome['commands'][0]
    assert command['exit_code'] == 101 and command['timeout'] is False
    stderr = read(work / 'charon.stderr.txt')
    assert (len(stderr), sha(stderr)) == (command['stderr_bytes'], command['stderr_sha256'])
    assert b'(signal: 25)' in stderr
    assert b'memory allocation of ' not in stderr
    path = guarded(work / 'behavior_core.llbc')
    reference = register(path)
    assert reference['bytes'] == CAP == 192 * 1024**2
    info = path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1
    wrong = dict(reference, sha256='0' * 64)
    try:
        checked(wrong, path)
    except ValueError as error:
        assert str(error) == 'AdmissionArtifactIdentity'
    else:
        raise ValueError('PartialArchiveControlAccepted')
    archive = guarded(stage / 'partial.llbc.gz')
    with archive.open('xb') as destination:
        with gzip.GzipFile(filename='', mode='wb', fileobj=destination, compresslevel=1, mtime=0) as encoded:
            with checked(reference, path).open('rb') as original:
                for block in iter(lambda: original.read(65536), b''):
                    encoded.write(block)
        destination.flush()
        os.fsync(destination.fileno())
    assert archive.stat().st_size <= 48 * 1024**2
    digest, count = hashlib.sha256(), 0
    with archive.open('rb') as raw_transport:
        with gzip.GzipFile(fileobj=raw_transport, mode='rb') as restored:
            with path.open('rb') as original:
                while True:
                    block = restored.read(65536)
                    expected = original.read(65536)
                    assert block == expected
                    if not block:
                        break
                    count += len(block)
                    assert count <= CAP
                    digest.update(block)
    assert (count, digest.hexdigest()) == (reference['bytes'], reference['sha256'])
    digest = hashlib.sha256()
    with archive.open('rb') as stream:
        for block in iter(lambda: stream.read(65536), b''):
            digest.update(block)
    plan = dict(format='core038.partial-ir-preservation080.v1', raw=reference,
        raw_status='size-limited incomplete output; not accepted proof input',
        gzip=dict(path=str(archive), bytes=archive.stat().st_size, sha256=digest.hexdigest()),
        original_metadata=dict(device=info.st_dev, inode=info.st_ino, mode=stat.S_IMODE(info.st_mode),
            uid=info.st_uid, gid=info.st_gid, mtime_ns=info.st_mtime_ns, atime_ns=info.st_atime_ns),
        full_byte_roundtrip_verified=True, wrong_digest_rejected_before_unlink=True,
        receipt_sha256=sha(receipt_raw), source_after_sha256=sha(after_raw),
        result_sha256=sha(result_raw), stderr_sha256=sha(stderr),
        controller_sha256=sha(source), artifact_guard_sha256=sha(guard_source),
        restoration='Restore exactly192MiB from the complete gzip stream, verify all raw bytes/SHA and restore mode/uid/gid/timestamps BEFORE any historical raw-path consumer. The restored file remains incomplete and must never be treated as valid IR or passed off as a successful extraction.',
        whole_product_complete=False)
    plan_path = guarded(stage / 'plan.json')
    plan_path.write_text(json.dumps(plan, indent=2) + '\n')
    public = guarded(E / 'admission080-partial-ir-preservation001.json')
    with public.open('x') as out:
        out.write(json.dumps(plan, indent=2) + '\n')
    sync_retained([stage / 'controller.py', stage / 'artifact-guard-before.py',
        stage / 'preflight.json', archive, plan_path, public], [stage, E])
    now = path.lstat()
    assert (now.st_dev, now.st_ino, now.st_nlink, now.st_size, stat.S_IMODE(now.st_mode),
        now.st_uid, now.st_gid, now.st_mtime_ns) == (info.st_dev, info.st_ino, 1, info.st_size,
        stat.S_IMODE(info.st_mode), info.st_uid, info.st_gid, info.st_mtime_ns)
    checked(reference, path)
    assert read(F / 'inputs/admission_artifact080.py') == guard_source
    path.unlink()
    sync_retained([], [work])
    verify(R, E, quality['files_manifest'])
    report = dict(format='core038.combined-admission080-result.v1', run='admission080-combined001',
        worker_exit=1, charon_exit=101, child_signal=25, classification='output_file_size_limit',
        partial_bytes=CAP, complete_output=False, proof_status='not_checked',
        raw_partial_retired_after_complete_gzip_roundtrip=True,
        retained_partial_transport=plan['gzip'], preservation_plan=str(public),
        resource_stop=receipt['stop_reason'], native_source_unchanged=True,
        candidate_source_unchanged=True, tree_empty=True, group_empty=True,
        no_leftovers=True, wall_ns=receipt['wall_ns'], direct_waited=receipt['direct_waited'],
        direct_waited_scope=receipt['direct_waited_scope'],
        scope='Private combined full-root candidate reaches a192MiB partial IR and file-size signal rather than the earlier pre-output allocation failure. No successful complete graph, inspector, Aeneas, mathematical/native equivalence, performance or production acceptance follows. Every physical/per-run limit remains unchanged.',
        whole_product_complete=False)
    target = guarded(E / 'admission080-combined-result001.json')
    with target.open('x') as out:
        out.write(json.dumps(report, indent=2) + '\n')
    sync_retained([target], [E])
    print(json.dumps(dict(run=report['run'], classification=report['classification'],
        partial_raw_bytes=CAP, gzip_bytes=plan['gzip']['bytes'],
        gross_raw_cache_bytes_retired=CAP, whole_product_complete=False)))


if __name__ == '__main__':
    main()
