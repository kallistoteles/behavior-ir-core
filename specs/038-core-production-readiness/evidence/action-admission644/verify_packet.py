"""Verify the assignment, command guard and declared field correspondence receipts."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile


ROOT = Path(__file__).resolve().parent
TREE = {
    "assignment": "2e91a8b01a44b40d73a02ce72d697d007835f8c6",
    "guard": "cd29e8290241df6276f845b7f81ec853c8e1f29a",
    "field": "aa1d38916af0ff2d499404e76c386417903a1285",
}


def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def members():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.action-assignment-and-command-fields644.v1"
    parts = []
    for row in index["parts"]:
        assert re.fullmatch(r"stage644\.tar\.xz\.part\d\d", row["name"])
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


def map_models(raw):
    for old, new in (
        ("axiom alloc.collections.btree.map.BTreeMap (K : Type _) (V : Type _) (A :\n  Type _) : Type",
         "structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n"
         "  entries : List (K × V)"),
        ("axiom serde_json.map.Map (K : Type _) (V : Type _) : Type",
         "structure serde_json.map.Map (K : Type u) (V : Type v) where\n  entries : List (K × V)"),
    ):
        assert raw.count(old.encode()) == 1
        raw = raw.replace(old.encode(), new.encode())
    return raw


def study(files, label, direct, wide, op, diagnostic, opaque, type_logs, proof_logs, roots, kernel, rejected, prior, test_total):
    def raw(path):
        return files[f"{label}/{path}"]

    def load(path):
        return json.loads(raw(path))

    subject = load("subject.json")
    exact = load("scope.json")
    acquire = load(direct + "-receipt.json")
    emit = load("Direct" + direct + "-receipt.json")
    result = load("result.json")
    assert subject["tree"] == acquire["input_tree"] == TREE[label]
    assert subject == exact["trial"] == result["trial"]
    assert acquire["exit"] == emit["exit"] == result["exit"] == 0
    assert acquire["intermediate"] == result["ir"] == binding(raw(direct + ".llbc"))
    assert exact["start_from"] == ["crate::admit::typecheck::" + op] and exact["opaque"] == opaque
    ir = load(direct + ".llbc")
    opts = ir["translated"]["options"]
    assert not ir["has_errors"] and opts["start_from"] == exact["start_from"] and opts["opaque"] == opaque
    assert not any(opts[key] for key in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for path, entry in exact["exact_sources"].items():
        src = raw("source/" + path)
        assert entry == {"blob": blob(src), "binding": binding(src)}
        [file] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                  and row["name"].get("Local") == path]
        assert file["contents"].encode() == src
    assert f"def admit.typecheck.{op}\n".encode() in raw("generated/Funs.lean")
    wide_receipt = load(wide + "-receipt.json")
    wide_emitter = load("Direct" + wide + "-receipt.json")
    wide_result = load("result-with-format.json")
    assert wide_receipt["input_tree"] == subject["tree"] and wide_receipt["exit"] == 0
    assert wide_result["trial"] == subject and wide_result["exit"] == wide_emitter["exit"] == 2
    assert wide_receipt["intermediate"] == wide_result["ir"]
    assert diagnostic.encode() in raw("Direct" + wide + ".stdout")

    def compiled(log, source):
        receipt = load(f"lean/logs/{log}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(source)
        assert receipt["log"] == binding(raw(f"lean/logs/{log}.log"))

    for name, log in (
        ("TypesExternal", type_logs[0]), ("Types", type_logs[1]),
        ("FunsExternal", "Direct" + direct + "-FunsExternal"), ("Funs", "Direct" + direct + "-Funs"),
    ):
        generated = name + ("_Template" if name.endswith("External") else "") + ".lean"
        before = raw("generated/" + generated)
        assert result["products"][generated] == binding(before)
        after = raw(f"lean/project/Direct{direct}/{name}.lean")
        assert after == (map_models(before) if name == "TypesExternal" and label != "field" else before)
        compiled(log, after)
    for name, log in proof_logs.items():
        compiled(log, raw(f"lean/project/{name}.lean"))
    assert set(load("lean/axioms.json")) == set(roots)
    closure = set(load("lean/kernel-axioms.json")["closure"])
    assert "sorryAx" not in closure
    for log, status, marker in (
        (kernel + "-kernel", 0, f"Fresh default kernel accepted {len(roots)} roots"),
        (kernel + "-invalid-proof", 1, f"declaration type mismatch, '{rejected}'"),
    ):
        receipt = load(f"lean/logs/{log}.json")
        logs = raw(f"lean/logs/{log}.log")
        assert receipt["exit"] == status and receipt["log"] == binding(logs) and marker.encode() in logs

    native = load("native/results.json")
    assert native["subject"] == subject and native["predecessor"] == prior["subject"]
    assert native["build"]["exit"] == native["clippy"]["exit"] == 0
    assert native["clippy"]["log"] == binding(raw("native/locked-clippy.log"))
    assert native["records"].keys() == prior["records"].keys()
    for name, record in native["records"].items():
        before = prior["records"][name]
        assert record["run"]["exit"] == 0 and record["run"]["log"] == before["run"]["log"]
        assert record["executable"] != before["executable"]
    assert native["cases"].keys() == prior["cases"].keys()
    for name, current in native["cases"].items():
        old = prior["cases"][name]
        assert current["run"]["exit"] == 0 and current["run"]["log"] == old["run"]["log"]
        assert current["cases"] == old["cases"] and current["inputs"] == old["inputs"]
    assert sum(row["cases"] for row in native["cases"].values()) == 1787
    tests = raw("native/command-contract-tests.log")
    assert native["command_tests"]["exit"] == 0 and native["command_tests"]["log"] == binding(tests)
    totals = re.findall(rb"test result: ok\. (\d+) passed; 0 failed; 0 ignored;", tests)
    assert sum(map(int, totals)) == native["command_passed"] == test_total
    assert b"all_new_semantic_domains_match_an_independent_binary_oracle ... ok" in tests
    return native


def main():
    files = members()
    assert json.loads(files["previous/remote-readback.json"])["commit"] == "f25ded5d1e2be3d40107161c07b16ca8d505c598"
    prior = files["previous/archive-index.json"]
    assert blob(prior) == "9622a6d027b7ee94c2198412561a17fce6b826e5"
    assert binding(files["previous/native-results.json"]) == json.loads(prior)["files"]["references/native/results.json"]
    assignment = study(
        files, "assignment", "AssignmentEffect642", "AssemblyAssignment642", "assignment_effect",
        "lines 1612:24-1618:18", [
            "crate::admit::typecheck::_::expr", "crate::admit::typecheck::exact_store",
            "crate::admit::typecheck::convert", "crate::admit::hash::effect",
            "crate::semantic::types::coerce", "crate::semantic::types::fixed_scale",
            "crate::semantic::types::_::fmt", "crate::semantic::types::_::clone",
            "crate::semantic::types::_::eq", "crate::semantic::expr::_::clone",
        ], ("structured-json-TypesExternal", "structured-json-Types"),
        {"CheckedAssignment": "checked-assignment-bounded-codes", "AssignmentDiagnostics": "AssignmentDiagnostics",
         "AssignmentCoverageChecks": "AssignmentCoverageChecks"},
        ("CheckedAssignment.keepLocation", "CheckedAssignment.refusedValue", "CheckedAssignment.exactSuccess",
         "CheckedAssignment.exactDiagnostic", "CheckedAssignment.exactAppend", "CheckedAssignment.refusedTarget",
         "AssignmentDiagnostics.exactDuplicate", "AssignmentDiagnostics.exactConversionMessage",
         "AssignmentDiagnostics.exactRefusedConversion"),
        "assignment-coverage", "AssignmentDiagnostics.exactRefusedConversion",
        json.loads(files["previous/native-results.json"]), 30,
    )
    guard = study(
        files, "guard", "CommandGuard643", "AssemblyGuard643", "command_guard", "lines 1641:16-1646:17",
        ["crate::admit::typecheck::_::boolean", "crate::admit::hash::expr"],
        ("DirectCommandGuard643-TypesExternal", "DirectCommandGuard643-Types"),
        {"CommandGuard": "command-guard-proof", "CommandGuardChecks": "CommandGuardChecks"},
        ("CommandGuard.explicitGuard", "CommandGuard.defaultGuard"),
        "command-guard", "CommandGuard.defaultGuard", assignment, 34,
    )
    study(
        files, "field", "CommandField644", "AssemblyCommandField644", "command_field_index", "lines 1646:12-1662:13", [],
        ("DirectCommandField644-TypesExternal", "DirectCommandField644-Types"),
        {"CommandFieldLookup": "command-field-bounded-proof", "CommandFieldLookupChecks": "CommandFieldLookupChecks"},
        ("CommandFieldLookup.exactOffset", "CommandFieldLookup.exactFind"),
        "command-field", "CommandFieldLookup.exactFind", guard, 34,
    )
    assignments = "assignment/assignment-observations/"
    diagnostics = json.loads(files[assignments + "result.json"])
    corpus = files[assignments + "corpus.json"]
    assert diagnostics["corpus_sha256"] == binding(corpus)["sha256"]
    assert diagnostics["cases"] == len(json.loads(corpus)) == 48
    assert diagnostics["receipts"]["before"]["tree"] == json.loads(files["previous/native-results.json"])["subject"]["tree"]
    assert diagnostics["receipts"]["after"]["tree"] == TREE["assignment"]
    for label, receipt in diagnostics["receipts"].items():
        assert receipt["output_sha256"] == binding(files[assignments + label + ".jsonl"])["sha256"]
    assert files[assignments + "before.jsonl"] == files[assignments + "after.jsonl"]
    mixed = "field/mixed-payload-cases/"
    results = json.loads(files[mixed + "result.json"])
    assert results["receipts"]["before"]["tree"] == TREE["guard"]
    assert results["receipts"]["after"]["tree"] == TREE["field"]
    for label, receipt in results["receipts"].items():
        assert receipt["run"]["exit"] == 0 and receipt["run"]["log"] == binding(files[mixed + label + ".jsonl"])
    assert results["receipts"]["before"]["executable"] != results["receipts"]["after"]["executable"]
    assert files[mixed + "before.jsonl"] == files[mixed + "after.jsonl"]
    observations = [json.loads(row) for row in files[mixed + "after.jsonl"].splitlines()]
    assert results["cases"] == len(observations) == 56
    assert sum("evaluation" in row["result"] for row in observations) == 6
    print("Verified 13 fresh proof roots and exact assignment, guard and command field evidence on 3 Rust trees.")


if __name__ == "__main__":
    main()
