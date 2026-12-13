"""Recompute the resident syscall attribution and verify exact comparison bindings."""

import hashlib
import io
import json
from pathlib import Path
from contextlib import contextmanager
import sys
import tempfile
import tarfile

FORMAT = "core038.commit-io554.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage554.tar.xz.part{slot:02d}"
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


@contextmanager
def replay_sources(files):
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        for name in ('analyze.py', 'partition127.py', 'trace_support127.py'):
            (root / name).write_bytes(files[name])
        sys.path.insert(0, temp)
        try:
            from analyze import analyzed
            yield analyzed
        finally:
            sys.path.remove(temp)


def verify(folder):
    files = load_bytes(folder)

    def record(name):
        return json.loads(files[name])

    profile = record('profile.json')
    audit = record('audit.json')
    assert audit['scope'] == profile and profile['configuration'] == [256, 8, 8, 128]
    assert not profile['primary_latency_qualification'] and not profile['protected_artifact_access']
    subject = record('comparison/subject.json')
    endpoint = record('comparison/endpoints.json')['arms']['candidate']
    source = record('comparison/audit.json')
    assert profile['tree'] == subject['tree'] == endpoint['tree'] == source['source']['tree']
    assert subject['commit'] == source['source']['commit'] == '5be69936189cdb58a855503d3593af4ab3896f8d'
    assert subject['tree'] == '4d83d67745aee32bc76a52f053634beb4f5ae5f1'
    earlier = next(row for row in source['trials'] if row['trial'] == profile['comparison_trial'])
    assert earlier['config'] == profile['configuration'] and earlier['p95_ns'] > 65_000_000
    for action in ('run', 'restart'):
        receipt = record(f'candidate/{action}-receipt.json')
        assert receipt['exit'] == 0 and receipt['stop'] is None
        assert endpoint['endpoint']['path'] in receipt['argv']
    trace_run = record('candidate/run-receipt.json')
    restart_run = record('candidate/restart-receipt.json')
    assert profile['strace'] in trace_run['argv'] and profile['strace'] not in restart_run['argv']
    assert files['candidate/products.json'] == files['comparison/trials/03-n256-h8-candidate/products.json']
    products = record('candidate/products.json')
    assert len(products) == audit['exact']['products'] == 692
    restart = record('candidate/work/case/restart-result.json')
    observation = record('candidate/work/case/result.json')
    assert restart['no_append'] and restart['exact_original_response']
    assert observation['full_original_eight_observations']
    assert observation['final_history'] == restart['history']
    assert len(observation['all_samples']) == audit['exact']['observations'] == 136
    assert all(row['exact_reply_history_record_support'] and row['affected_entities'] == 1
               for row in observation['all_samples'])
    assert audit['exact']['recoveries_without_append'] == 1
    with replay_sources(files) as analyzed:
        result = analyzed(audit, observation, files['candidate/work/syscalls.txt'].decode())
    assert result == record('analysis.json')
    assert result['matched_barriers'] == 136 * 8 and result['tail_count'] == 7
    assert result['metrics']['complete']['p95_ns'] == observation['p95_ns']
    print('Verified 692 exact products and restart, 1,088 traced barriers and two rejection controls.')


if __name__ == '__main__':
    verify(Path(__file__).resolve().parent)
