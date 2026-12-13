"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
import lzma
from pathlib import Path
import re
import tarfile

FORMAT = "core038.wire-profile541.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage541.tar.xz.part{slot:02d}"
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


from statistics import median


def verify(folder):
    files = load_bytes(folder)

    def json_file(path):
        return json.loads(files[path])

    root = "proof/"
    trial = json_file(root + "subject.json")
    exact = files[root + "admit.rs"]
    assert binding(exact) == trial["source"]["binding"]
    assert hashlib.sha1(f"blob {len(exact)}\0".encode() + exact).hexdigest() == trial["source"]["blob"]
    response = json_file(root + "result.json")
    assert response["trial"] == trial and response["exit"] == 0
    assert binding(files[root + "PublicAdmissionProfile541.llbc"]) == response["ir"]
    source_path = trial["source"]["path"]
    ir = json_file(root + "PublicAdmissionProfile541.llbc")
    assert not ir["has_errors"]
    translation = ir["translated"]
    [source] = [row for row in translation["files"] if row and row["crate_name"] == "behavior_core"
                and row["name"].get("Local") == source_path]
    assert source["contents"].encode() == exact
    options = translation["options"]
    assert options["start_from"] == ["crate::admit::admit_wire"]
    assert set(options["opaque"]) == {
        "crate::admit::validate_command_wire_limits", "crate::admit::graph::evaluation_order",
        "crate::admit::typecheck::build_module", "crate::admit::resolve::declarations",
    }
    assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for name in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        raw = name + ("_Template" if name.endswith("External") else "") + ".lean"
        assert binding(files[root + "generated/" + raw]) == response["products"][raw]
        receipt = json_file(f"{root}lean/logs/{name}-mounted.json")
        assert receipt["exit"] == 0
        assert receipt["source"] == binding(files[f"{root}lean/project/DirectPublicAdmissionProfile541/{name}.lean"])
    for label, outcome, marker in (
        ("profile-fresh-replay", 0, b"Fresh default kernel accepted 5 roots"),
        ("profile-rejected-replay", 1, b"declaration type mismatch"),
        ("ReboundProfileProof", 1, b"case Err"),
    ):
        where = f"{root}lean/logs/{label}"
        report = json_file(where + ".json")
        log = files[where + ".log"]
        assert report["exit"] == outcome and report["log"] == binding(log) and marker in log

    compared = json_file(root + "native/native-result.json")
    assert compared["subject"] == trial and compared["graphs"] == 65536
    assert compared["graph_run"]["exit"] == 0
    assert sum(value["cases"] for value in compared["matrices"].values()) == 1752
    assert all(value["run"]["exit"] == 0 for value in compared["matrices"].values())
    profile = json_file(root + "native/profile-result.json")
    assert profile["trial"] == trial
    assert profile["native"]["stage540"]["observation"] == profile["native"]["stage541"]["observation"]
    assert len(profile["native"]["stage541"]["observation"]) == 5

    enc = json_file("serialization/audit.json")
    duration_ms = []
    assert enc["arms"]["baseline"]["inputs"] == enc["arms"]["candidate"]["inputs"]
    for role, arm in enc["arms"].items():
        raw = files[f"serialization/receipts/{role}.jsonl"]
        assert binding(raw) == arm["run"]["log"] and arm["run"]["exit"] == 0
        for line, result in zip(raw.splitlines(), arm["results"], strict=True):
            row = json.loads(line)
            assert row["exact_bytes"] and row["operation"] == result["operation"]
            assert row["response_bytes"] == result["response_bytes"] and row["program_bytes"] == result["program_bytes"]
            assert [r["round"] for r in row["rounds"]] == list(range(7))
            for measurement in ("response_ns", "program_ns"):
                assert all(len(r[measurement]) == 256 for r in row["rounds"])
                medians = [median(r[measurement]) for r in row["rounds"]]
                assert result["times"][measurement]["round_medians_ns"] == medians
                assert result["times"][measurement]["median_of_round_medians_ns"] == median(medians)
                if measurement == "response_ns":
                    duration_ms.append(median(medians) / 1e6)
    assert len(duration_ms) == 4
    assert (folder / "wire-profile.patch").read_bytes() == files[root + "wire-profile.patch"]
    return {"tree": trial["tree"], "native_reports": 67293, "lean_roots": 5, "isolated_responses_ms": duration_ms}


if __name__ == "__main__":
    import sys

    print(json.dumps(verify(Path(sys.argv[1]))))
