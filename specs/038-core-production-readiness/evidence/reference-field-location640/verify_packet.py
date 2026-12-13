"""Verify exact reference field location extraction, proof, and comparison receipts."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile


ROOT = Path(__file__).resolve().parent
TREE = "aecf772d197ad516d289d0ceb5317b7f68c3dfd4"


def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def members():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.reference-field-location640.v1"
    parts = []
    for row in index["parts"]:
        assert re.fullmatch(r"stage640\.tar\.xz\.part\d\d", row["name"])
        part = (ROOT / row["name"]).read_bytes()
        assert binding(part) == row["binding"]
        parts.append(part)
    compressed = b"".join(parts)
    assert binding(compressed) == index["archive"]
    files = {}
    with tarfile.open(fileobj=io.BytesIO(compressed), mode="r:xz") as tar:
        for member in tar:
            path = Path(member.name)
            assert member.isfile() and not path.is_absolute() and ".." not in path.parts
            assert member.name not in files and member.name in index["files"] and member.size <= 24 * 1024**2
            raw = tar.extractfile(member).read()
            assert binding(raw) == index["files"][member.name]
            files[member.name] = raw
    assert files.keys() == index["files"].keys()
    return files


def main():
    files = members()
    def load(name):
        return json.loads(files[name])

    assert load("previous/remote-readback.json")["commit"] == "4283f1bfc35aa4a513fb622c3d1843fa46f7c150"
    assert git_blob(files["previous/archive-index.json"]) == "a9e0e34a17cc61cf893c4ebb9a59dac489af7118"
    prior = load("previous/archive-index.json")["files"]
    assert binding(files["previous/native-results.json"]) == prior["framing/native/results.json"]
    subject = load("location/subject.json")
    pinned = load("location/binding.json")
    assert subject["tree"] == TREE and pinned["result"] == subject
    filename = pinned["path"]
    source = files["location/source/" + filename]
    assert binding(source) == pinned["source"]
    assert b"fn reference_field_location(" in source and b"let loc = reference_field_location(item, field);" in source
    exact = load("location/scope.json")
    acquired = load("location/ReferenceLocation640-receipt.json")
    emitted = load("location/DirectReferenceLocation640-receipt.json")
    result = load("location/result.json")
    assert result["trial"] == exact["trial"] == subject and acquired["input_tree"] == TREE
    assert exact["exact_sources"][filename] == {"blob": git_blob(source), "binding": binding(source)}
    assert exact["start_from"] == ["crate::admit::typecheck::reference_field_location"] and exact["opaque"] == []
    assert acquired["exit"] == emitted["exit"] == result["exit"] == 0
    assert acquired["intermediate"] == result["ir"]
    assert b"def admit.typecheck.reference_field_location\n" in files["location/generated/Funs.lean"]
    assert load("location/result-with-format.json")["exit"] == 2
    assert load("location/result-with-format.json")["trial"] == subject
    assert b"crates/behavior-core/src/admit/typecheck.rs', lines 1456:4-1492:5" in files["location/DirectAssemblyLocation640.stdout"]

    for name in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        suffix = "_Template" if name.endswith("External") else ""
        before = files[f"location/generated/{name}{suffix}.lean"]
        assert before == files[f"proof/project/DirectReferenceLocation640/{name}.lean"]
        assert binding(before) == result["products"][name + suffix + ".lean"]
        compiled = load(f"proof/logs/DirectReferenceLocation640-{name}.json")
        assert compiled["exit"] == 0 and compiled["source"] == binding(before)
    for name in ("ReferenceLocation", "ReferenceLocationChecks"):
        compiled = load(f"proof/logs/{name}.json")
        assert compiled["exit"] == 0 and compiled["source"] == binding(files[f"proof/project/{name}.lean"])
    roots = load("proof/axioms.json")
    assert set(roots) == {"ReferenceLocation.exactClone", "ReferenceLocation.exactOffset", "ReferenceLocation.exactLocation"}
    assert "sorryAx" not in load("proof/kernel-axioms.json")["closure"]
    for label, (status, marker) in {
        "location-kernel": (0, b"Fresh default kernel accepted 3 roots"),
        "location-invalid-proof": (1, b"declaration type mismatch, 'ReferenceLocation.exactLocation'"),
    }.items():
        checked = load(f"proof/logs/{label}.json")
        log = files[f"proof/logs/{label}.log"]
        assert checked["exit"] == status and checked["log"] == binding(log) and marker in log

    native = load("location/native/results.json")
    old = load("previous/native-results.json")
    assert native["subject"] == subject and native["predecessor"] == old["subject"]
    assert native["build"]["exit"] == native["clippy"]["exit"] == 0
    assert native["clippy"]["log"] == binding(files["location/native/locked-clippy.log"])
    assert native["records"].keys() == old["records"].keys()
    for label, current in native["records"].items():
        earlier = old["records"][label]
        assert current["run"]["exit"] == 0 and current["run"]["log"] == earlier["run"]["log"]
        assert current["executable"] != earlier["executable"]
    assert native["cases"].keys() == old["cases"].keys()
    for label, current in native["cases"].items():
        earlier = old["cases"][label]
        assert current["run"]["exit"] == 0 and current["run"]["log"] == earlier["run"]["log"] and current["cases"] == earlier["cases"]
    assert sum(row["cases"] for row in native["cases"].values()) == 1787
    tests = files["location/native/command-contract-tests.log"]
    assert native["command_tests"]["exit"] == 0 and native["command_tests"]["log"] == binding(tests)
    counts = re.findall(rb"test result: ok\. (\d+) passed; 0 failed; 0 ignored;", tests)
    assert len(counts) == 3 and sum(map(int, counts)) == native["command_passed"] == 17
    print("Verified three fresh proof roots, unchanged emitted Lean, and 17 native admission and identity tests.")


if __name__ == "__main__":
    main()
