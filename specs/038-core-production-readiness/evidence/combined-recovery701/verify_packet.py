"""Verify the combined source Journal interruption evidence and the package retry boundary."""

import hashlib
import io
import json
import re
from math import ceil
from pathlib import Path
from statistics import median
import tarfile

FORMAT = "core038.combined-recovery701.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage701.tar.xz.part{slot:02d}"
        piece = (folder / item["name"]).read_bytes()
        assert 0 < len(piece) <= 90000 and binding(piece) == item["binding"]
        pieces.append(piece)
    archive = b"".join(pieces)
    assert binding(archive) == index["archive"] and len(archive) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as tar:
        for member in tar:
            path = Path(member.name)
            assert not path.is_absolute() and ".." not in path.parts and not DENIED.intersection(path.parts)
            assert member.isfile() and member.name not in files and member.size <= 16 * 1024**2
            files[member.name] = data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files


def git_blob(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()


def verify_recovery(files):

    def record(name):
        return json.loads(files[name])

    all_results = record('recovery/result.json')
    profile = record('recovery/profile.json')
    assert all_results['profile'] == profile
    assert all_results['mount'][:3] == profile['mount'] == ['/data', 'ext4', '/dev/vdb']
    assert profile['conditional_device_qualification'] is False
    assert profile['protected_artifact_access'] is False
    assert set(all_results['reports']) == {'candidate'}
    for role, label in (('candidate', 'canonical'),):
        report = record('recovery/' + role + '/result.json')
        subject = record(label + '/subject.json')
        source = label + '/source/'
        assert report == all_results['reports'][role]
        assert report['source'] == {key: subject[key] for key in ('commit', 'tree')}
        assert report['source']['tree'] == '6913f619654afcaf8783ce6852f19f547fb37020'
        assert report['source']['commit'] == 'ffd7a12c0109676da6ffe57bc94e182c9dc98901'
        canonical = record(label + '/canonical-result.json')
        latency = record('resident/audit.json')
        assert canonical['subject'] == subject and canonical['receipt']['exit'] == 0
        assert latency['source'] == report['source'] and latency['calculated_passes'] == latency['measured_trials'] == 5
        assert report['lock'] == binding(files[source + 'Cargo.lock'])
        journal = files[source + 'crates/behavior-store/src/journal.rs']
        assert b'fn crash_matrix_exercises_every_declared_publication_boundary()' in journal
        assert b'fn operation_response_survives_real_process_exits()' in journal
        assert b'fn migration_response_survives_real_process_exits()' in journal
        assert b'fn publication_crash_boundaries()' in journal
        assert b'fn operational_errors_preserve_uncertain_acceptance_and_exact_retry()' in journal
        assert git_blob(journal) == '5b1688a5ee8f88ebfdebc2ab20480f10253c5afe'
        assert git_blob(files[source + 'crates/behavior-store/tests/journal_backend.rs']) == '1fe95277b11c4e4ad31aa28b5cc0b400fbf52bda'
        build = record('recovery/' + role + '/build.json')
        assert build['exit'] == 0 and build['cause'] is None
        assert build['stdout'] == binding(files['recovery/' + role + '/build.log'])
        assert build['stderr'] == binding(files['recovery/' + role + '/build.stderr'])
        assert all(arg in build['argv'] for arg in ('--release', '--offline', '--locked', '--no-run'))
        artifacts = [json.loads(line) for line in files['recovery/' + role + '/build.log'].decode().splitlines() if line.startswith('{')]
        for name in ('behavior_store', 'journal_backend'):
            [entry] = [row for row in artifacts if row.get('reason') == 'compiler-artifact' and row['target']['name'] == name
                       and row.get('executable') and row['profile']['test']]
            assert report['binaries'][name]['path'] == entry['executable']
        assert set(report['tests']) == {'process', 'journal'}
        for suite, count, binary in (('process', 9, 'behavior_store'), ('journal', 28, 'journal_backend')):
            receipt = record('recovery/' + role + f'/{suite}.json')
            assert receipt == report['tests'][suite]['receipt'] and receipt['exit'] == 0 and receipt['cause'] is None
            assert receipt['stdout'] == binding(files['recovery/' + role + f'/{suite}.log'])
            assert receipt['stderr'] == binding(files['recovery/' + role + f'/{suite}.stderr'])
            assert report['binaries'][binary]['path'] in receipt['argv']
            log = files['recovery/' + role + f'/{suite}.log']
            assert f'test result: ok. {count} passed; 0 failed;'.encode() in log
            assert report['tests'][suite]['passed'] == count
        trace = files['recovery/' + role + '/worker-exits.txt']
        assert report['trace'] == binding(trace)
        codes = {code: len(re.findall(rb'\bexit_group\(' + code.encode() + rb'\)', trace)) for code in ('86', '87')}
        assert report['exit_codes'] == codes == {'86': 72, '87': 4}
    print('Verified the exact combined release candidate, 37 passing recovery tests and 76 witnessed exit or error cases.')


def verify(folder):
    files = load_bytes(folder)

    def record(name):
        return json.loads(files[name])

    previous = record('qualification/remote-readback.json')
    index = record('qualification/archive-index.json')['files']
    assert previous['commit'] == 'ae8476c182a4a864a770fab78154ac9cce8681bd'
    for name in ('qualification/resident-independent-audit.json', 'resident/audit.json', 'canonical/subject.json',
                 'canonical/canonical-result.json', 'canonical/source/Cargo.lock'):
        assert index[name] == binding(files[name])
    subject = record('canonical/subject.json')
    report = record('qualification/resident-independent-audit.json')
    assert report['subject'] == subject and report['pass_count'] == 5
    assert report['p95_limit_ns'] == 65_000_000
    assert sum(row['products'] for row in report['trials']) == 3721
    assert sum(row['recoveries_without_append'] for row in report['trials']) == 6
    verify_recovery(files)
    first = record('first-package/package.json')
    retry = record('package-retry/shallow-boundary.json')
    check = files['first-package/release-check.log']
    assert retry['subject'] == subject and retry['first_exit'] == first
    assert first['status'] == 'finished' and first['exit'] == 1 and first['stop'] is None
    assert retry['first_release_check_sha256'] == binding(check)['sha256']
    assert f"Failed to traverse parents of commit {subject['commit']}".encode() in check
    assert b'SOURCE_DATE_EPOCH="$(git log -1 --format=%ct)"' in files['package-retry/release-build.sh']
    assert retry['arms']['source-a'] == retry['arms']['source-b']
    for arm in retry['arms'].values():
        assert arm == {'commit': subject['commit'], 'tree': subject['tree'],
                       'source_date_epoch': arm['source_date_epoch'], 'shallow': True}
        assert isinstance(arm['source_date_epoch'], int) and arm['source_date_epoch'] > 0
    print('Verified exact recovery, the previous static package failure and the same-source shallow retry input.')


if __name__ == '__main__':
    verify(Path(__file__).resolve().parent)
