"""Verify action profile selection, exact archived replay and mixed Journal recovery."""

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
    assert index["format"] == "core038.bound-replay694.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage694.tar.xz.part{position:02d}"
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



V1 = "behavior.complete_resulting_state.v1"
V2 = "behavior.complete_resulting_state.v2"
TREE = "50b90a43e7fa03e1897d8a9231594b0ae92e4d8f"


def verify_source(files, load):
    names = {
        "behavior-core/src/eval.rs": "44a8041eaefd82d5c46fdd07ab586fd581128ec3",
        "behavior-core/src/record.rs": "941831f67d6188a4c5ab5ec5008ff0b1a3206201",
        "behavior-store/src/store.rs": "4af9a6edbf8e7e2a5114c4d52296853fbab47816",
    }
    for source, expected in names.items():
        assert blob(files["source/" + source]) == expected
    subject = load("source/subject.json")
    assert subject["tree"] == TREE and subject["commit"] == "4751448b24185ad32ac5935db6a184deb55949f6"
    assert subject["baseline_tree"] == load("source/baseline.json")["tree"] == "5ec471c2b3a57b8ed8bba28ab2b9befe9e33ca38"
    build = load("build/result.json")
    assert build["subject"] == subject and build["build"]["exit"] == 0
    assert build["build"]["log"] == binding(files["build/locked-release-build.log"])
    return build


def verify_action(files, load, build):
    previous = load("previous/archive-index.json")["files"]
    native = load("native/core.json")
    assert native["subject"] == build["subject"] and native["core_library"] == build["library"]
    assert native["link"]["exit"] == native["run"]["exit"] == 0
    assert native["fixtures"] == previous["native/fixtures.json"] == binding(files["previous/native/fixtures.json"])
    assert native["baseline"] == previous["native/measured.jsonl"] == binding(files["previous/native/measured.jsonl"])
    current = files["native/observed.jsonl"]
    assert native["run"]["log"] == binding(current)
    before = list(map(json.loads, files["previous/native/measured.jsonl"].splitlines()))
    after = list(map(json.loads, current.splitlines()))
    assert len(before) == len(after) == native["cases"] == 16
    for prior, frame in zip(before, after, strict=True):
        assert frame["archive_replay"] == frame["fresh_replay"] == {"matches": True}
        assert frame["archive_provider"] and frame["prepared_exact"] and frame["live_exact"]
        assert frame["profile_swap"]["matches"] is False
        assert frame["unsupported"]["matches"] is False
        reduced = {key: frame[key] for key in ("case", "record", "reads", "calls")}
        assert reduced["case"] == prior["case"]
        if frame["case"].endswith("-inline"):
            assert reduced == prior and frame["record"]["validation_profile"] == V1
            assert frame["archive_live"] and frame["archive_prepared"]
        else:
            assert frame["record"]["validation_profile"] == V2 and prior["record"]["result"] == "ERROR"
            expected = "ALLOW" if frame["case"].endswith("-18-derived") else "DENY"
            assert frame["record"]["result"] == expected
            assert [(r["phase_state"], r["value"]) for r in frame["record"]["derived"]] == [("S", 14), ("S'", 18)]
            assert ["target", "x"] in frame["reads"]
            assert not frame["archive_live"] and not frame["archive_prepared"]


def verify_journal(files, load, build):
    ledger = load("native/journal.json")
    assert ledger["subject"] == build["subject"] and ledger["core_library"] == build["library"]
    assert ledger["link"]["exit"] == 0 and set(ledger["runs"]) == {"0.7", "0.8"}
    for language, report in ledger["runs"].items():
        publish = files[f"native/{language}-publish.jsonl"]
        reopen = files[f"native/{language}-reopen.jsonl"]
        assert report["publish"]["exit"] == report["reopen"]["exit"] == 0
        assert report["publish"]["log"] == binding(publish) and report["reopen"]["log"] == binding(reopen)
        assert set(report["journal"]) == {f"journal-{position:020d}.json" for position in range(4)}
        events = list(map(json.loads, publish.splitlines()))
        head = json.loads(reopen)
        assert [event["head"]["position"] for event in events] == [1, 2, 3]
        assert [item["bundle"]["record"]["validation_profile"] for item in events[:2]] == [V1, V2]
        assert all("does not reproduce" in item["substitution_refusal"] for item in events[:2])
        assert events[-1]["head"] == head["head"] and events[-1]["response"] == head["response"]
        assert head["already_committed"] and json.loads(head["response"])["outcome"]["record"]["validation_profile"] == V2
        for kind in ("data", "behavior", "index"):
            assert head[kind]["ok"] and head[kind]["checked"] == 3


def verify_read(files, load, build):
    result = load("read/result.json")
    assert result["fixtures"] == binding(files["read/fixtures.json"])
    assert result["reports"]["versioned"]["subject"] == build["subject"]
    assert result["reports"]["measured"]["subject"]["tree"] == "f991097c41674442399c5141b2b660d536ddb47b"
    original = files["read/measured.jsonl"]
    assert original == files["read/versioned.jsonl"]
    for row in result["reports"].values():
        assert row["link"]["exit"] == row["run"]["exit"] == 0
        assert row["run"]["log"] == binding(original) and row["cases"] == 4
    for frame in map(json.loads, original.splitlines()):
        assert frame["replay"]["matches"]
        if frame["case"].endswith("-inline"):
            assert frame["record"]["result"] == "VALUE" and frame["record"]["value"] == 14
        else:
            assert frame["record"]["result"] == "EVALUATION_ERROR" and "value" not in frame["record"]


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    assert load("previous/remote-readback.json")["commit"] == "33943e1a47f5be8b1ada30811e95337c13cf9936"
    build = verify_source(files, load)
    verify_action(files, load, build)
    verify_journal(files, load, build)
    verify_read(files, load, build)
    qualified = load("tests/result.json")
    tests = files["tests/tests.log"]
    assert qualified["subject"] == build["subject"] and qualified["run"]["exit"] == 0
    assert qualified["run"]["log"] == binding(tests)
    counts = re.findall(rb"test result: ok\. (\d+) passed; 0 failed; (\d+) ignored", tests)
    assert len(counts) == 18 and sum(int(passed) for passed, _ in counts) == 335
    assert sum(int(ignored) for _, ignored in counts) == 6
    initial = load("initial-tests/result.json")
    assert initial["subject"] == qualified["subject"] and initial["run"]["exit"] == 101
    assert initial["run"]["log"] == binding(files["initial-tests/tests.log"])
    print("Verified 16 exact archived decisions, eight corrected actions, two mixed Journal histories and four stable reads.")
