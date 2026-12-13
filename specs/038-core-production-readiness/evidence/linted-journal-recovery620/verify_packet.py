"""Verify exact-source Journal interruption cases and process witness counts."""

import hashlib
import io
import json
import re
from pathlib import Path
import tarfile

FORMAT = "core038.linted-journal-recovery620.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage620.tar.xz.part{slot:02d}"
        piece = (folder / item["name"]).read_bytes()
        assert 0 < len(piece) <= 45000 and binding(piece) == item["binding"]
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


def verify(folder):
    files = load_bytes(folder)

    def record(name):
        return json.loads(files[name])

    all_results = record('result.json')
    profile = record('profile.json')
    assert record('previous/qualified-readback.json')['commit'] == '90b295aa1efa9004d99606856a18de0871ac9535'
    assert record('previous/branch-readback.json')['commit'] == '337ed5fd14325345d3103c516a92db16c69f3289'
    assert all_results['profile'] == profile
    assert all_results['mount'][:3] == profile['mount'] == ['/data', 'ext4', '/dev/vdb']
    assert profile['conditional_device_qualification'] is False
    assert profile['protected_artifact_access'] is False
    assert set(all_results['reports']) == {'candidate'}
    for role, label in (('candidate', 'qualified-linted-module'),):
        report = record(role + '/result.json')
        subject = record(label + '/subject.json')
        source = label + '/source/'
        assert report == all_results['reports'][role]
        assert report['source'] == {key: subject[key] for key in ('commit', 'tree')}
        assert report['source']['tree'] == '545ef354b28814a26f523f8528481150fa7046f4'
        assert report['source']['commit'] == '4bcc937134d81c78381062fed30331a9bdcc19ec'
        canonical = record(label + '/canonical-result.json')
        latency = record(label + '/resident/audit.json')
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
        build = record(role + '/build.json')
        assert build['exit'] == 0 and build['cause'] is None
        assert build['stdout'] == binding(files[role + '/build.log'])
        assert build['stderr'] == binding(files[role + '/build.stderr'])
        assert all(arg in build['argv'] for arg in ('--release', '--offline', '--locked', '--no-run'))
        artifacts = [json.loads(line) for line in files[role + '/build.log'].decode().splitlines() if line.startswith('{')]
        for name in ('behavior_store', 'journal_backend'):
            [entry] = [row for row in artifacts if row.get('reason') == 'compiler-artifact' and row['target']['name'] == name
                       and row.get('executable') and row['profile']['test']]
            assert report['binaries'][name]['path'] == entry['executable']
        assert set(report['tests']) == {'process', 'journal'}
        for suite, count, binary in (('process', 9, 'behavior_store'), ('journal', 28, 'journal_backend')):
            receipt = record(role + f'/{suite}.json')
            assert receipt == report['tests'][suite]['receipt'] and receipt['exit'] == 0 and receipt['cause'] is None
            assert receipt['stdout'] == binding(files[role + f'/{suite}.log'])
            assert receipt['stderr'] == binding(files[role + f'/{suite}.stderr'])
            assert report['binaries'][binary]['path'] in receipt['argv']
            log = files[role + f'/{suite}.log']
            assert f'test result: ok. {count} passed; 0 failed;'.encode() in log
            assert report['tests'][suite]['passed'] == count
        trace = files[role + '/worker-exits.txt']
        assert report['trace'] == binding(trace)
        codes = {code: len(re.findall(rb'\bexit_group\(' + code.encode() + rb'\)', trace)) for code in ('86', '87')}
        assert report['exit_codes'] == codes == {'86': 72, '87': 4}
    print('Verified the exact Stage 610 tree, 37 passing recovery tests and 76 witnessed exit or error cases.')


if __name__ == '__main__':
    verify(Path(__file__).resolve().parent)
