"""Verify the exact combined candidate quality gate receipts and their source binding."""

import hashlib
import io
import json
import re
from pathlib import Path, PurePosixPath
import tarfile

ROOT = Path(__file__).resolve().parent
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}



def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def read_archive():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.combined-quality699.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage699.tar.xz.part{position:02d}"
        piece = (ROOT / row["name"]).read_bytes()
        assert 0 < len(piece) <= 90000 and binding(piece) == row["binding"]
        parts.append(piece)
    archive = b"".join(parts)
    assert binding(archive) == index["archive"] and len(archive) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as tar:
        for member in tar:
            path = PurePosixPath(member.name)
            assert not path.is_absolute() and ".." not in path.parts and not DENIED.intersection(path.parts)
            assert member.isfile() and member.name not in files and member.size <= 24 * 1024**2
            data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
            files[member.name] = data
    assert files.keys() == index["files"].keys()
    return files

EXPECTED_TREE = '6913f619654afcaf8783ce6852f19f547fb37020'
EXPECTED_BASELINE = 'f991097c41674442399c5141b2b660d536ddb47b'


def check_source(files, fetch):
    prior = fetch('previous/remote-readback.json')
    assert prior['commit'] == 'aa50a0e54f91b4c0b9ea92729d74a7fb93e66293'
    report = fetch('quality/quality-verification.json')
    assert report['lease']['previous_publication'] == prior['commit']
    patch = fetch('previous/review-delta.json')
    assert fetch('previous/business-readback.json')['commit'] == '651c032e54d3d675b93c6b2b9f8c7e99ec237215'
    candidate = fetch('candidate/subject.json')
    assert patch['candidate'] == report['candidate'] == candidate
    assert candidate['tree'] == patch['reconstructed_tree'] == EXPECTED_TREE
    assert patch['baseline'] == report['baseline'] and report['baseline']['tree'] == EXPECTED_BASELINE
    raw = files['quality/candidate-commit.raw']
    actual = hashlib.sha1(f'commit {len(raw)}\0'.encode() + raw).hexdigest()
    assert actual == candidate['commit'] == 'ffd7a12c0109676da6ffe57bc94e182c9dc98901'
    assert raw.splitlines()[0] == f'tree {EXPECTED_TREE}'.encode()
    pins = report['pins']
    assert set(pins) == {'Cargo.lock', 'consumer/Cargo.lock', 'scripts/gates.sh'} and not set(patch['changed']) & set(pins)
    for name, row in pins.items():
        data = files['candidate/source/' + name]
        assert row == {'git_blob': blob(data), 'binding': binding(data)}
    old = files['previous/test_native.sh']
    assert old.count(EXPECTED_BASELINE.encode()) == 1
    assert old.replace(EXPECTED_BASELINE.encode(), EXPECTED_TREE.encode()) == files['candidate/test_native.sh']
    return report, candidate


def check_runs(files, fetch, report, candidate):
    gates = files['candidate/source/scripts/gates.sh']
    expected = re.findall(rb'^gate "([^"\n]+)" ', gates, re.M)
    assert len(expected) == 13
    receipt = fetch('candidate/canonical-result.json')
    assert receipt['subject'] == candidate and len(receipt['steps']) == len(expected)
    assert receipt['receipt'] == report['pass']['receipt'] == fetch('candidate/receipts/canonical.json')
    for kind, code, directory in (('pass', 0, 'receipts'), ('earlier_failure', 1, 'parallel-canonical-failure')):
        details = report[kind]
        raw = files[f'candidate/{directory}/canonical.log']
        state = fetch(f'candidate/{directory}/canonical.json')
        assert state['status'] == 'finished' and (state['exit'], state['stop']) == (code, None)
        assert details['receipt'] == state and details['log'] == binding(raw)
        if code:
            assert b'a_process_cancellation_is_not_authenticated_as_resource_exhaustion' in raw
            assert b'Text file busy (os error 26)' in raw and raw.rstrip().endswith(b'gates: FAILED cargo test')
        else:
            assert re.findall(rb'^gates: ([^\n]+)', raw, re.M) == expected + [b'OK']
            profile = fetch('candidate/profile.json')
            assert profile['candidate_tree'] == EXPECTED_TREE and state['wall_seconds'] <= profile['canonical_wall_seconds']
            assert state['max_sampled_bytes'] <= profile['owned_limit_bytes']
            found = {}
            for name, section in re.findall(rb'^gates: ([^\n]+)\n(.*?)(?=^gates: |\Z)', raw, re.M | re.S):
                if name == b'OK':
                    continue
                totals = [(int(p), int(i)) for p, i in re.findall(rb'test result: ok\. (\d+) passed; 0 failed; (\d+) ignored;', section)]
                found[name.decode()] = {'passed': sum(n for n, _ in totals), 'ignored': sum(n for _, n in totals)}
            assert found == receipt['steps'] == report['steps']
            assert found['cargo test'] == {'passed': 1797, 'ignored': 29}
            assert found['external consumer'] == {'passed': 143, 'ignored': 0}
            assert b'test result: ok. 24 passed; 0 failed;' in raw
    retry = fetch('candidate/serial-retry.json')
    assert retry == report['serial_retry'] and retry['source_tree'] == EXPECTED_TREE
    assert retry['test_threads'] == 1 and retry['test_commands_unchanged']
    assert report['launcher']['command'].startswith('RUST_TEST_THREADS=1 bash ')


if __name__ == '__main__':
    files = read_archive()
    fetch = lambda path: json.loads(files[path])
    report, candidate = check_source(files, fetch)
    check_runs(files, fetch, report, candidate)
    print('Verified all 13 canonical gates on the exact combined candidate and retained the earlier fixture failure.')
