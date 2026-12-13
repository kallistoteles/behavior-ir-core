"""Verify exact checked framing, native command tests, and fresh kernel receipts."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile


ROOT = Path(__file__).resolve().parent
TREE = "0a4fd9d516dda42a7680899b17c2ece9a175f15d"


def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def bodies(raw):
    text = raw.decode().replace("_root_.Bool", "Bool").replace("_root_.Unit", "Unit")
    return {key: value.encode() for key, value in re.findall(
        r"^(?:def|theorem)\s+([\w.]+)([\s\S]*?)(?=\n\n(?:/--|end behavior_core|@\[))", text, re.M)}


def members():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.command-emission-framing639.v1"
    parts = []
    for row in index["parts"]:
        assert re.fullmatch(r"stage639\.tar\.xz\.part\d\d", row["name"])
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

    assert load("previous/remote-readback.json")["commit"] == "79bd3cac8d101ac8a55c5098b7fcd0eb982fa637"
    assert git_blob(files["previous/archive-index.json"]) == "b6caf24c474ddf17f1fd5c1749afad02b68a07df"
    assert git_blob(files["earlier/archive-index.json"]) == "5fe83d8c4223ddd7b09b811b0ef7a1b3c85ccfb4"
    prior = load("previous/archive-index.json")["files"]
    earlier = load("earlier/archive-index.json")["files"]
    assert binding(files["previous/native-results.json"]) == prior["registry/native/results.json"]
    assert binding(files["earlier/FramingBodies.lean"]) == earlier["302/project/Framing302/FramingBodies.lean"]
    assert binding(files["earlier/CheckedFraming.lean"]) == earlier["302/project/CheckedFraming.lean"]
    subject = load("framing/subject.json")
    source_binding = load("framing/binding.json")
    assert subject["tree"] == TREE and source_binding["result"] == subject
    path = source_binding["path"]
    source = files["framing/source/" + path]
    assert binding(source) == source_binding["source"]
    assert b'e.finish("behavior.command_emission.v1")' in source
    assert b"fn count(&mut self, n: usize) -> Result<(), crate::commands::CommandError>" in source
    scope = load("framing/scope.json")
    acquired = load("framing/CommandEmission639-receipt.json")
    translated = load("framing/DirectCommandEmission639-receipt.json")
    result = load("framing/result.json")
    assert scope["trial"] == result["trial"] == subject and acquired["input_tree"] == TREE
    assert scope["start_from"] == ["crate::admit::hash::command_emission"]
    assert scope["exact_sources"][path] == {"blob": git_blob(source), "binding": binding(source)}
    assert acquired["exit"] == translated["exit"] == result["exit"] == 0
    assert acquired["intermediate"] == result["ir"]
    wide = load("framing/result-with-format.json")
    assert wide["exit"] == 2 and wide["trial"] == subject and not wide["products"]
    diagnostics = files["framing/DirectAssemblyFraming639.stdout"]
    assert b"crates/behavior-core/src/admit/typecheck.rs', lines 1442:12-1447:13" in diagnostics
    assert b"command_emission" not in diagnostics and b"CheckedEnc" not in diagnostics

    mount = load("proof/mount.json")
    original = bodies(files["earlier/FramingBodies.lean"])
    current = bodies(files["framing/generated/Funs.lean"])
    assert mount["scope"] == subject and len(mount["functions"]) == 8
    for key, digest in mount["functions"].items():
        assert original[key] == current[key] and binding(current[key]) == digest
    assert "admit.hash.Enc.finish" in current and "admit.hash.command_emission" in current
    for name in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        suffix = "_Template" if name.endswith("External") else ""
        before = binding(files[f"framing/generated/{name}{suffix}.lean"])
        after = binding(files[f"proof/project/DirectCommandEmission639/{name}.lean"])
        assert mount["files"][name] == {"raw": before, "mounted": after}
        assert before == result["products"][name + suffix + ".lean"]
        assert (name == "FunsExternal") == (before != after)

    native = load("framing/native/results.json")
    old_native = load("previous/native-results.json")
    assert native["subject"] == subject and native["predecessor"] == old_native["subject"]
    assert native["build"]["exit"] == native["clippy"]["exit"] == 0
    assert native["clippy"]["log"] == binding(files["framing/native/locked-clippy.log"])
    assert native["records"].keys() == old_native["records"].keys()
    for role, record in native["records"].items():
        before = old_native["records"][role]
        assert record["run"]["exit"] == 0 and record["run"]["log"] == before["run"]["log"]
        assert record["executable"] != before["executable"]
    assert native["cases"].keys() == old_native["cases"].keys()
    for key, row in native["cases"].items():
        old = old_native["cases"][key]
        assert row["run"]["exit"] == 0 and row["run"]["log"] == old["run"]["log"] and row["cases"] == old["cases"]
    assert sum(row["cases"] for row in native["cases"].values()) == 1787
    tests = files["framing/native/command-contract-tests.log"]
    counts = re.findall(rb"test result: ok\. (\d+) passed; 0 failed; 0 ignored;", tests)
    assert native["command_tests"]["exit"] == 0 and native["command_tests"]["log"] == binding(tests)
    assert len(counts) == 5 and sum(map(int, counts)) == native["command_passed"] == 54
    assert b"all_new_semantic_domains_match_an_independent_binary_oracle ... ok" in tests

    theorems = load("proof/axioms.json")
    assert len(theorems) == 10 and "CommandEmissionBytes.exactEmission" in theorems
    assert "CommandEmissionBytes.stopsAtRejectedField" in theorems
    assert "sorryAx" not in load("proof/kernel-axioms.json")["closure"]
    for label in ("CheckedFraming", "CommandEmissionBytes", "EmissionChecks"):
        compiled = load(f"proof/logs/{label}.json")
        assert compiled["exit"] == 0 and compiled["source"] == binding(files[f"proof/project/{label}.lean"])
    for label, (status, marker) in {
        "emission-kernel": (0, b"Fresh default kernel accepted 10 roots"),
        "emission-invalid-proof": (1, b"declaration type mismatch, 'CommandEmissionBytes.exactEmission'"),
    }.items():
        checked = load(f"proof/logs/{label}.json")
        log = files[f"proof/logs/{label}.log"]
        assert checked["exit"] == status and checked["log"] == binding(log) and marker in log
    print("Verified 10 fresh proof roots, 8 matching count/text definitions, and the 54 native contract tests.")


if __name__ == "__main__":
    main()
