"""Verify source-bound synthesized-reference proof and native comparison receipts."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile


ROOT = Path(__file__).resolve().parent
TREE = "a319baf30fb01330aa91b3341f7cd3283ded043d"


def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def members():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.reference-synthesis641.v1"
    parts = []
    for row in index["parts"]:
        assert re.fullmatch(r"stage641\.tar\.xz\.part\d\d", row["name"])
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

    assert load("previous/remote-readback.json")["commit"] == "d8dddd4493b2834c284c4184377ac9398f308d9d"
    assert git_blob(files["previous/archive-index.json"]) == "2029a16b44bd2d50532de03fccc8e3e8fa271e28"
    prior = load("previous/archive-index.json")["files"]
    assert binding(files["previous/native-results.json"]) == prior["location/native/results.json"]
    subject = load("references/subject.json")
    pinned = load("references/binding.json")
    assert subject["tree"] == TREE and pinned["result"] == subject
    filename = pinned["path"]
    source = files["references/source/" + filename]
    assert binding(source) == pinned["source"]
    assert b"fn synthesize_reference_constraints(" in source and b"fn reference_constraint(" in source
    exact = load("references/scope.json")
    acquired = load("references/ReferenceCloneBoundary641-receipt.json")
    emitted = load("references/DirectReferenceCloneBoundary641-receipt.json")
    result = load("references/result.json")
    assert result["trial"] == exact["trial"] == subject and acquired["input_tree"] == TREE
    for location, record in exact["exact_sources"].items():
        pinned_source = files["references/source/" + location]
        assert record == {"blob": git_blob(pinned_source), "binding": binding(pinned_source)}
    assert len(exact["exact_sources"]) == 4 and filename in exact["exact_sources"]
    assert exact["start_from"] == ["crate::admit::typecheck::reference_constraint",
                                  "crate::admit::typecheck::synthesize_reference_constraints"]
    assert exact["opaque"] == ["crate::admit::hash::expr", "crate::admit::hash::constraint",
                              "crate::semantic::expr::_::clone", "crate::semantic::types::_::clone"]
    assert acquired["exit"] == emitted["exit"] == result["exit"] == 0
    assert acquired["intermediate"] == result["ir"] == binding(files["references/ReferenceCloneBoundary641.llbc"])
    ir = load("references/ReferenceCloneBoundary641.llbc")
    assert not ir["has_errors"] and ir["translated"]["options"]["opaque"] == exact["opaque"]
    for location in exact["exact_sources"]:
        [file] = [entry for entry in ir["translated"]["files"] if entry and entry["crate_name"] == "behavior_core"
                  and entry["name"].get("Local") == location]
        assert file["contents"].encode() == files["references/source/" + location]
    funs = files["references/generated-clone-boundary/Funs.lean"]
    for function in (b"reference_field_location", b"reference_constraint", b"synthesize_reference_constraints"):
        assert b"def admit.typecheck." + function + b"\n" in funs
    assert load("references/DirectSynthesizedReferences641-receipt.json")["exit"] == 2
    assert b"semantic/types.rs', lines 125:16-125:21" in files["references/DirectSynthesizedReferences641.stdout"]
    assert load("references/result-with-format.json")["exit"] == 2
    assert load("references/result-with-format.json")["trial"] == subject
    assert b"crates/behavior-core/src/admit/typecheck.rs', lines 1536:8-1594:9" in files["references/DirectAssemblyReferences641.stdout"]

    for name, label in (
        ("TypesExternal", "structured-map-TypesExternal"), ("Types", "structured-map-Types"),
        ("FunsExternal", "DirectReferenceCloneBoundary641-FunsExternal"), ("Funs", "DirectReferenceCloneBoundary641-Funs"),
    ):
        suffix = "_Template" if name.endswith("External") else ""
        before = files[f"references/generated-clone-boundary/{name}{suffix}.lean"]
        after = files[f"proof/project/DirectReferenceCloneBoundary641/{name}.lean"]
        assert binding(before) == result["products"][name + suffix + ".lean"]
        if name == "TypesExternal":
            before = before.replace(
                b"axiom alloc.collections.btree.map.BTreeMap (K : Type _) (V : Type _) (A :\n  Type _) : Type",
                b"structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n"
                b"  entries : List (K \xc3\x97 V)",
            ).replace(
                b"axiom alloc.collections.btree.map.Iter (K : Type _) (V : Type _) : Type",
                b"structure alloc.collections.btree.map.Iter (K : Type u) (V : Type v) where\n"
                b"  remaining : List (K \xc3\x97 V)",
            )
        assert before == after
        compiled = load(f"proof/logs/{label}.json")
        assert compiled["exit"] == 0 and compiled["source"] == binding(after)
    for name in ("ReferenceLocation", "ReferenceSynthesis", "ReferenceTraversal", "ReferenceSynthesisChecks"):
        compiled = load(f"proof/logs/{name}.json")
        assert compiled["exit"] == 0 and compiled["source"] == binding(files[f"proof/project/{name}.lean"])
    roots = load("proof/axioms.json")
    assert set(roots) == {
        "ReferenceLocation.exactLocation", "ReferenceSynthesis.exactNode", "ReferenceSynthesis.exactConstraint",
        "ReferenceTraversal.exactMembership", "ReferenceTraversal.exactFieldStep", "ReferenceTraversal.exactFields",
        "ReferenceTraversal.exactEntities", "ReferenceTraversal.exactSynthesis",
    }
    assert "sorryAx" not in load("proof/kernel-axioms.json")["closure"]
    for label, (status, marker) in {
        "synthesis-kernel": (0, b"Fresh default kernel accepted 8 roots"),
        "synthesis-invalid-proof": (1, b"declaration type mismatch, 'ReferenceTraversal.exactSynthesis'"),
    }.items():
        checked = load(f"proof/logs/{label}.json")
        log = files[f"proof/logs/{label}.log"]
        assert checked["exit"] == status and checked["log"] == binding(log) and marker in log

    native = load("references/native/results.json")
    old = load("previous/native-results.json")
    assert native["subject"] == subject and native["predecessor"] == old["subject"]
    assert native["build"]["exit"] == native["clippy"]["exit"] == 0
    assert native["clippy"]["log"] == binding(files["references/native/locked-clippy.log"])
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
    tests = files["references/native/command-contract-tests.log"]
    assert native["command_tests"]["exit"] == 0 and native["command_tests"]["log"] == binding(tests)
    counts = re.findall(rb"test result: ok\. (\d+) passed; 0 failed; 0 ignored;", tests)
    assert len(counts) == 3 and sum(map(int, counts)) == native["command_passed"] == 17
    direct = "references/reference-observations/"
    oracle = load(direct + "result.json")
    expected = load(direct + "expected.json")
    inputs = load(direct + "corpus.json")
    assert [row["case"] for row in expected] == [row["case"] for row in inputs]
    assert len(expected) == oracle["cases"] == 32
    assert sum(len(row["constraints"]) for row in expected) == oracle["constraints"] == 64
    assert oracle["receipts"]["before"]["executable"] != oracle["receipts"]["after"]["executable"]
    for label, study in (("before", old["subject"]), ("after", subject)):
        receipt = oracle["receipts"][label]
        measurements = files[direct + label + ".jsonl"]
        assert receipt["subject"] == study and receipt["run"]["exit"] == 0
        assert receipt["run"]["log"] == binding(measurements)
        assert [json.loads(row) for row in measurements.splitlines()] == expected
    assert files[direct + "before.jsonl"] == files[direct + "after.jsonl"]
    print("Verified eight fresh proof roots, unchanged emitted Lean bodies, and 64 synthesized constraints against the independent oracle.")


if __name__ == "__main__":
    main()
