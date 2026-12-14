"""Verify read profile selection, exact archived replay and fresh-process delivery."""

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
    assert index["format"] == "core038.read-binding695.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage695.tar.xz.part{position:02d}"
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



PROFILE = "behavior.nested_bound_fields.v1"
TREE = "c4828dca39713a5ce65f573f5832423081427c8b"
MATCH = {"matches": True}


def verify_source(files, load):
    names = {
        "eval.rs": "48f60f3744173c9cad280ac75bd4a72c36d28ee4",
        "read.rs": "e7dfb06a689009fba6121e04f6e99f92ab3088c9",
    }
    for source, expected in names.items():
        assert blob(files["source/" + source]) == expected
    subject = load("source/subject.json")
    assert subject["tree"] == TREE and subject["commit"] == "674b00ab92ff514d674af50c9db344b3c1277e90"
    assert subject["baseline_tree"] == load("source/baseline.json")["tree"] == "50b90a43e7fa03e1897d8a9231594b0ae92e4d8f"
    build = load("build/result.json")
    assert build["subject"] == subject and build["build"]["exit"] == 0
    assert build["build"]["log"] == binding(files["build/locked-release-build.log"])
    return build


def verify_reads(files, load, build, previous):
    assert binding(files["previous/read/fixtures.json"]) == previous["read/fixtures.json"]
    assert binding(files["previous/read/versioned.jsonl"]) == previous["read/versioned.jsonl"]
    raw_fixture = files["native/fixtures.json"]
    assert load("native/fixtures.json")[:4] == load("previous/read/fixtures.json")
    for role, base in (("baseline", load("source/baseline.json")), ("corrected", build["subject"])):
        receipt = load(f"native/{role}.json")
        assert receipt["subject"] == base and receipt["fixtures"] == binding(raw_fixture)
        assert receipt["link"]["exit"] == receipt["run"]["exit"] == 0 and receipt["cases"] == 6
        assert receipt["previous_fixtures"] == previous["read/fixtures.json"]
        assert receipt["run"]["log"] == binding(files[f"native/{role}.jsonl"])
    assert load("native/corrected.json")["library"] == build["library"]
    assert load("native/baseline.json")["library"] == load("native/journal.json")["libraries"]["baseline"]["core"]
    before = files["native/baseline.jsonl"].splitlines()
    after = files["native/corrected.jsonl"].splitlines()
    assert before[:4] == files["previous/read/versioned.jsonl"].splitlines()
    assert len(before) == len(after) == 6
    for earlier, fresh in zip(map(json.loads, before), map(json.loads, after), strict=True):
        assert earlier["case"] == fresh["case"]
        assert all(fresh[key] == MATCH for key in ("replay", "archive_replay", "archive_prepared", "fresh_prepared"))
        assert fresh["codec"] and fresh["archive_codec"] and fresh["marker_binds_identity"]
        assert all(fresh[key]["matches"] is False for key in ("unsupported", "swap", "archive_retag"))
        assert "unsupported read evaluation profile" in fresh["unsupported"]["diff"]
        old = earlier["record"]
        new = fresh["record"]
        assert new["format"] == old["format"] and new["value"] == 14 and new["observed"] == [["target", "x"]]
        if fresh["case"].endswith("-inline"):
            assert new == old and "evaluation_profile" not in new
        else:
            assert new["evaluation_profile"] == PROFILE and new["record_id"] != old["record_id"]
            assert new["derived"][0]["value"] == 14
            if fresh["case"].endswith("-shadow"):
                assert old["result"] == "VALUE" and old["value"] == 95 and old["observed"] == [["shadow", "x"]]
            else:
                assert old["result"] == "EVALUATION_ERROR"


def verify_journal(files, load, build):
    journal = load("native/journal.json")
    assert journal["libraries"]["corrected"]["subject"] == build["subject"]
    assert journal["libraries"]["corrected"]["core"] == build["library"]
    assert journal["libraries"]["baseline"]["subject"] == load("source/baseline.json")
    assert journal["fixtures"] == binding(files["native/fixtures.json"])
    assert set(journal["runs"]) == {"0.7", "0.8"} and set(journal["links"]) == {"baseline", "corrected"}
    assert all(receipt["exit"] == 0 for receipt in journal["links"].values())
    for wire, detail in journal["runs"].items():
        assert set(detail["journal"]) == {"journal-00000000000000000000.json"}
        phases = detail["phases"]
        assert set(phases) == {"retain-archive", "recover-archive", "retain-fresh", "recover-fresh"}
        frames = {}
        for phase, receipt in phases.items():
            raw = files[f"native/{wire}-{phase}.jsonl"]
            assert receipt["exit"] == 0 and receipt["log"] == binding(raw)
            frames[phase] = json.loads(raw)
        assert all(row["head"] == frames["retain-archive"]["head"] for row in frames.values())
        for label in ("archive", "fresh"):
            saved = frames[f"retain-{label}"]
            recovered = frames[f"recover-{label}"]
            assert saved["response"] == recovered["response"] and recovered["head"]["position"] == 0
            assert recovered["read"] == recovered["invocation"] == MATCH
            inner = json.loads(recovered["response"])["outcome"]["record"]
            assert inner["format"] == ("behavior.read_record.v1" if wire == "0.7" else "behavior.read_record.v2")
            if label == "archive":
                assert inner["result"] == "EVALUATION_ERROR" and "evaluation_profile" not in inner
            else:
                assert inner["evaluation_profile"] == PROFILE and inner["result"] == "VALUE" and inner["value"] == 14



def verify_schemas(files, load, previous):
    prefix = "schema-qualification/"
    audit = load(prefix + "schema-result.json")
    assert audit["subject"] == load(prefix + "subject.json")
    assert audit["subject"]["tree"] == "6913f619654afcaf8783ce6852f19f547fb37020"
    records = (
        ("read", "read-record-v2.schema.json", 3, 2, (binding(files["native/baseline.jsonl"]),
                                                        binding(files["native/corrected.jsonl"]))),
        ("decision", "decision-record-0.8.schema.json", 16, 8, (previous["previous/native/measured.jsonl"],
                                                               previous["native/observed.jsonl"])),
    )
    for owner, name, count, new, inputs in records:
        row = audit[owner]
        old_schema = files[prefix + "previous/" + name]
        new_schema = files[prefix + "updated/" + name]
        assert row["previous_schema"] == binding(old_schema) and row["schema"] == binding(new_schema)
        assert row["outcomes"]["archived"] == {"cases": count, "accepted": count, "new_profile": 0, "input": inputs[0]}
        assert row["outcomes"]["corrected"] == {"cases": count, "accepted": count, "new_profile": new, "input": inputs[1]}
        old, revised = map(json.loads, (old_schema, new_schema))
        if owner == "read":
            assert revised["properties"].pop("evaluation_profile") == {"const": PROFILE}
        else:
            assert revised["properties"]["validation_profile"] == {
                "enum": ["behavior.complete_resulting_state.v1", "behavior.complete_resulting_state.v2"]
            }
            revised["properties"]["validation_profile"] = old["properties"]["validation_profile"]
        assert revised == old


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    assert load("previous/remote-readback.json")["commit"] == "f216b1eb070277caff9f194065a3dc93a88a0d94"
    previous = load("previous/archive-index.json")["files"]
    build = verify_source(files, load)
    verify_reads(files, load, build, previous)
    verify_journal(files, load, build)
    action = load("action-regression/result.json")
    raw = files["action-regression/observed.jsonl"]
    assert action["subject"] == build["subject"] and action["library"] == build["library"]
    assert action["cases"] == len(raw.splitlines()) == 16 and action["run"]["exit"] == action["link"]["exit"] == 0
    assert action["run"]["log"] == binding(raw) == previous["native/observed.jsonl"]
    qualified = load("tests/result.json")
    tests = files["tests/tests.log"]
    assert qualified["subject"] == build["subject"] and qualified["run"]["exit"] == 0
    assert qualified["run"]["log"] == binding(tests)
    counts = re.findall(rb"test result: ok\. (\d+) passed; 0 failed; (\d+) ignored", tests)
    assert len(counts) == 24 and sum(int(passed) for passed, _ in counts) == 348
    assert sum(int(ignored) for _, ignored in counts) == 5
    initial = load("initial-tests/result.json")
    assert initial["subject"] == qualified["subject"] and initial["run"]["exit"] == 101
    assert initial["run"]["log"] == binding(files["initial-tests/tests.log"])
    assert b"ModuleNotFoundError: No module named 'jsonschema'" in files["initial-tests/tests.log"]
    verify_schemas(files, load, previous)
    print("Verified six archived and six fresh reads, two unchanged journal heads and 16 exact action cases.")
