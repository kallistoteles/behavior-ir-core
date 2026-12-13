"""Verify the ordered registry's exact source, proof replay and native comparisons."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile


ROOT = Path(__file__).resolve().parent
TREE = "badeb7ac0a1b88a1e267de3579f289f71f5e088b"


def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def git_blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def bodies(raw):
    text = raw.decode().replace("_root_.Bool", "Bool")
    return {name: body.encode() for name, body in re.findall(
        r"^(?:def|theorem) ([\w.]+)\n([\s\S]*?)(?=\n\n(?:/--|end behavior_core|@\[))", text, re.M)}


def members():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.ordered-derived-registry638.v1"
    parts = []
    for row in index["parts"]:
        assert re.fullmatch(r"stage638\.tar\.xz\.part\d\d", row["name"])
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

    assert load("previous/remote-readback.json")["commit"] == "4673870c064a67f7ac43918752269585ab5d2770"
    assert git_blob(files["previous/archive-index.json"]) == "92ba775a9d19f4a408e2fc7e670cab9763f83dca"
    assert git_blob(files["earlier/archive-index.json"]) == "f9d37cbd4490d10dacc174d59d169c56c30e08cc"
    prior = load("previous/archive-index.json")["files"]
    earlier = load("earlier/archive-index.json")["files"]
    assert binding(files["previous/Funs.lean"]) == prior["subject/generated/Funs.lean"]
    assert binding(files["previous/native-results.json"]) == prior["native/results.json"]
    assert binding(files["earlier/Funs.lean"]) == earlier["graph/emitted/Funs.lean"]
    subject = load("registry/subject.json")
    assert subject["tree"] == TREE
    source_binding = load("registry/binding.json")
    assert source_binding["result"] == subject
    path = source_binding["path"]
    source = files["registry/source/" + path]
    assert binding(source) == source_binding["source"]
    assert source.count(b"fn ordered_derived_items(") == 1
    assert b"ordered_derived_items(&decls, &w.derived, &order, errs)" in source
    scope = load("registry/scope.json")
    acquired = load("registry/JoinedRegistry638-receipt.json")
    initial = load("registry/DirectJoinedRegistry638-receipt.json")
    isolated = load("registry/isolated-translation/DirectJoinedRegistry638-receipt.json")
    plan = load("registry/isolated-translation/plan.json")
    result = load("registry/result.json")
    assert scope["trial"] == result["trial"] == subject and acquired["input_tree"] == TREE
    assert scope["exact_sources"][path] == {"blob": git_blob(source), "binding": binding(source)}
    assert acquired["exit"] == isolated["exit"] == result["exit"] == 0
    assert acquired["intermediate"] == result["ir"] == plan["input"]
    assert initial["exit"] != 0 and initial["stop"] == "AssertionError: wall limit" and plan["previous"] == initial
    assert isolated["wall_seconds"] <= plan["wall_seconds"]
    assert load("registry/result-with-format.json")["exit"] == 2
    assert load("registry/result-with-format.json")["trial"] == subject
    assert b"admit::hash::CheckedEnc" in files["registry/DirectAssemblyRegistry638.stdout"]
    assert b"crates/behavior-core/src/admit/typecheck.rs', lines 1442:12-1447:13" in files["registry/DirectAssemblyRegistry638.stdout"]
    assert binding(files["registry/generated/Funs.lean"]) == result["products"]["Funs.lean"]
    old_graph, prior_graph, current = [bodies(files[name]) for name in
                                       ("earlier/Funs.lean", "previous/Funs.lean", "registry/generated/Funs.lean")]
    correspondence = load("registry/registry-bodies.json")
    assert correspondence["subject"] == subject
    for field, former, count in (("ordered_registry", old_graph, 5), ("reused", prior_graph, 118)):
        assert len(correspondence[field]) == count
        for key, digest in correspondence[field].items():
            assert former[key] == current[key] and binding(current[key]) == digest

    native = load("registry/native/results.json")
    old_native = load("previous/native-results.json")
    assert native["subject"] == subject and native["predecessor"] == old_native["subject"]
    assert native["build"]["exit"] == native["clippy"]["exit"] == 0
    assert native["clippy"]["log"] == binding(files["registry/native/locked-clippy.log"])
    for role, earlier_run in (("payload", old_native["payload"]["candidate"]["run"]), ("graphs", old_native["graphs"])):
        recorded = native["records"][role]["run"]
        assert recorded["exit"] == 0 and recorded["log"] == earlier_run["log"]
    for key, row in native["cases"].items():
        old = old_native["cases"][key]
        assert row["run"]["exit"] == 0 and row["run"]["log"] == old["run"]["log"] and row["cases"] == old["cases"]
    assert native["cases"].keys() == old_native["cases"].keys()
    assert sum(row["cases"] for row in native["cases"].values()) == 1787

    proof_binding = load("proof/proof-source-binding.json")
    for module in ("NativeDerivedRegistry", "NativeDerivedIndex"):
        assert binding(files[f"earlier/{module}.lean"]) == earlier[f"graph/proof/{module}.lean"] == proof_binding[module]["original"]
        mounted = binding(files[f"proof/project/{module}.lean"])
        receipt = load(f"proof/logs/{module}.json")
        assert receipt["exit"] == 0 and receipt["source"] == mounted == proof_binding[module]["mounted"]
    retained = load("proof/mount.json")
    for name in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        suffix = "_Template" if name.endswith("External") else ""
        assert retained[name]["original"] == binding(files[f"registry/generated/{name}{suffix}.lean"])
        assert retained[name]["mounted"] == binding(files[f"proof/project/DirectJoinedRegistry638/{name}.lean"])
    theorems = load("proof/axioms.json")
    assert len(theorems) == 5 and "NativeDerivedIndex.exactRegistry" in theorems
    closure = load("proof/kernel-axioms.json")["closure"]
    assert "admit.typecheck.derived_item" in closure and "sorryAx" not in closure
    for label, (status, marker) in {
        "registry-kernel": (0, b"Fresh default kernel accepted 5 roots"),
        "registry-invalid-proof": (1, b"declaration type mismatch, 'NativeDerivedIndex.exactRegistry'"),
    }.items():
        checked = load(f"proof/logs/{label}.json")
        log = files[f"proof/logs/{label}.log"]
        assert checked["exit"] == status and checked["log"] == binding(log) and marker in log
    print("Verified five fresh proof roots, 123 matching generated definitions, and the exact native comparison receipts.")


if __name__ == "__main__":
    main()
