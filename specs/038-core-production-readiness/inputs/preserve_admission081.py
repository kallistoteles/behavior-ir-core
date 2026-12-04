"""Preserve the complete closed081 graph before retiring its raw cache copy."""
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
from admission_artifact081 import checked
from retention_io068 import sync_retained


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    assert not guarded(P / 'active-tree.json').exists()
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    resource.setrlimit(resource.RLIMIT_CPU, (180, 180))
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (24 * 1024**2, 24 * 1024**2))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    stage = guarded(P / 'admission081-ir-preservation001')
    stage.mkdir(mode=0o700, exist_ok=False)
    source = read(Path(__file__))
    helper = read(F / 'inputs/admission_artifact081.py')
    guarded(stage / 'controller.py').write_bytes(source)
    guarded(stage / 'artifact-guard-before.py').write_bytes(helper)
    allocation = select_allocation(F, 'phase57')
    allocation_check(allocation)
    profile, profile_sha = select_profile(F, 'data-reserve3824')
    gate = GateRunner37(profile_path=profile, expected_sha=profile_sha, allocation_path=allocation)
    gate.control_paths = (F,)
    usage, free = observe(gate)
    growth = dict(cache_growth=32 * 1024**2, temporary_growth=0,
                  evidence_growth=16 * 1024, data_growth=16 * 1024)
    admit(gate.limits, usage, free, **growth)
    guarded(stage / 'preflight.json').write_text(json.dumps(dict(usage=usage,
        free=free, prospective_growth=growth, controller_sha256=sha(source))) + '\n')
    quality = json.loads(read(E / 'current-native-quality-022.json'))
    verify(R, E, quality['files_manifest'])
    receipt_raw = read(E / 'admission081-combined001/receipt.json')
    after_raw = read(E / 'admission081-combined001-source-after.json')
    receipt, after = json.loads(receipt_raw), json.loads(after_raw)
    require_closed(receipt, after, {1})
    work = guarded(P / 'typing-extractions/admission081combined001')
    result_raw = read(work / 'result.json')
    outcome = json.loads(result_raw)
    assert outcome['charon_succeeded'] is True and outcome['inspection_succeeded'] is True
    assert outcome['aeneas_succeeded'] is False and outcome['proof_status'] == 'not_checked'
    assert outcome['projection_source_unchanged'] is True
    assert [(row['label'], row['exit_code'], row['timeout']) for row in outcome['commands']] == [
        ('charon', 0, False), ('inspector', 0, False), ('aeneas', 2, False)]
    aeneas_out = read(work / 'aeneas.stdout.txt')
    assert b'Mixed declaration groups' in aeneas_out and b'not supported yet' in aeneas_out
    artifact = json.loads(read(work / 'artifact.json'))
    assert artifact == outcome['artifact']
    path = checked(artifact, work / 'behavior_core.llbc')
    info = path.lstat()
    closure_raw = read(work / 'body-closure.json')
    closure = json.loads(closure_raw)
    assert closure['local_body_counts'] == {'Structured': 694}
    assert len(closure['source_files']) == 18
    assert closure['actual_options']['start_from'] == ['crate::admit::admit_wire']
    archive = guarded(stage / 'complete.llbc.gz')
    with archive.open('xb') as destination:
        with gzip.GzipFile(filename='', mode='wb', fileobj=destination, compresslevel=1, mtime=0) as encoded:
            with path.open('rb') as original:
                for block in iter(lambda: original.read(65536), b''):
                    encoded.write(block)
        destination.flush()
        os.fsync(destination.fileno())
    assert archive.stat().st_size <= 24 * 1024**2
    count, checksum = 0, hashlib.sha256()
    with archive.open('rb') as stream:
        with gzip.GzipFile(fileobj=stream) as restored:
            with path.open('rb') as original:
                while True:
                    value, expected = restored.read(65536), original.read(65536)
                    assert value == expected
                    if not value:
                        break
                    count += len(value)
                    assert count <= 256 * 1024**2
                    checksum.update(value)
    assert (count, checksum.hexdigest()) == (artifact['bytes'], artifact['sha256'])
    encoded_sha = hashlib.sha256()
    with archive.open('rb') as stream:
        for value in iter(lambda: stream.read(65536), b''):
            encoded_sha.update(value)
    wrong = dict(artifact, sha256='0' * 64)
    try:
        checked(wrong, path)
    except ValueError as error:
        assert str(error) == 'AdmissionArtifactIdentity'
    else:
        raise ValueError('Admission081CorruptControlAccepted')
    plan = dict(format='core038.complete-ir-preservation081.v1', raw=artifact,
        gzip=dict(path=str(archive), bytes=archive.stat().st_size, sha256=encoded_sha.hexdigest()),
        metadata=dict(device=info.st_dev, inode=info.st_ino, mode=stat.S_IMODE(info.st_mode),
            uid=info.st_uid, gid=info.st_gid, mtime_ns=info.st_mtime_ns, atime_ns=info.st_atime_ns),
        complete_byte_roundtrip_verified=True, wrong_digest_rejected_before_unlink=True,
        receipt_sha256=sha(receipt_raw), source_after_sha256=sha(after_raw),
        result_sha256=sha(result_raw), body_closure_sha256=sha(closure_raw),
        controller_sha256=sha(source), artifact_guard_sha256=sha(helper),
        restoration='Restore the complete raw behavior_core.llbc at raw.path from the full gzip transport, verify every byte/SHA and restore mode/uid/gid/timestamps BEFORE any raw081 IR/inspector/Aeneas consumer. This is a complete private-candidate graph; Aeneas translation failed and no Core/native correctness claim follows.',
        whole_product_complete=False)
    body = (json.dumps(plan, indent=2) + '\n').encode()
    guarded(stage / 'plan.json').write_bytes(body)
    target = guarded(E / 'admission081-ir-preservation001.json')
    with target.open('xb') as out:
        out.write(body)
    sync_retained([stage / 'controller.py', stage / 'artifact-guard-before.py',
        stage / 'preflight.json', stage / 'plan.json', archive, target], [stage, E])
    now = path.lstat()
    assert (now.st_dev, now.st_ino, now.st_nlink, now.st_size, stat.S_IMODE(now.st_mode),
        now.st_uid, now.st_gid, now.st_mtime_ns) == (info.st_dev, info.st_ino, 1, info.st_size,
        stat.S_IMODE(info.st_mode), info.st_uid, info.st_gid, info.st_mtime_ns)
    checked(artifact, path)
    assert read(F / 'inputs/admission_artifact081.py') == helper
    path.unlink()
    sync_retained([], [work])
    verify(R, E, quality['files_manifest'])
    print(json.dumps(dict(complete_raw_bytes=count, gzip_bytes=plan['gzip']['bytes'],
        full_original_preserved=True, raw_cache_retired=True, native_source_unchanged=True,
        aeneas_translation='failed_mixed_declaration_groups', whole_product_complete=False)))


if __name__ == '__main__':
    main()
