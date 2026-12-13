"""Verify the source bindings, exact comparison and kernel receipts in this archive."""

from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile


TREE = "ce2f52d019636879a4ef7bb6e3e5d05527f4e1a6"
DECIMAL_TREE = "f4b6a1271eff51c20c375b96a322118a32e9db67"
RELEASE = "ae316a7ae4d1e1a6d19cdbce369498aabdff9095"
RELEASE_TREE = "6380aa7156439f62404ac45faeab2ddeb52e4929"
CHILD_TREE = "25f958e3b7c234456aa31a24e74f83ac9880652d"


def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def read_archive(root):
    index = json.loads((root / "archive-index.json").read_bytes())
    assert index["format"] == "core038.decimal-admission-traversal499.v1"
    chunks = []
    for number, item in enumerate(index["parts"], 1):
        name = f"stage499.tar.xz.part{number:02}"
        assert item["name"] == name
        data = (root / name).read_bytes()
        assert len(data) <= 45000 and binding(data) == item["binding"]
        chunks.append(data)
    payload = b"".join(chunks)
    assert len(payload) < 3 * 1024**2 and binding(payload) == index["archive"]
    files = {}
    with tarfile.open(fileobj=BytesIO(payload), mode="r:xz") as tar:
        for item in tar:
            name = PurePosixPath(item.name)
            assert item.isfile() and not name.is_absolute() and ".." not in name.parts
            assert item.size <= 16 * 1024**2 and item.name not in files
            with tar.extractfile(item) as stream:
                files[item.name] = stream.read()
    assert {name: binding(data) for name, data in files.items()} == index["files"]
    return files


def verify(root):
    files = read_archive(root)

    def obj(name):
        return json.loads(files[name])

    display = obj("lean/result.json")
    assert display["source"]["tree"] == DECIMAL_TREE and display["exit"] == 0
    assert display["products"] == {name.split("/")[-1]: binding(data)
        for name, data in files.items() if name.startswith("lean/emitted/")}
    scope = obj("lean/scope.json")
    assert scope["explicit_opaque_items"] == ["crate::semantic::types::_::fmt"]
    module = obj("lean/complete-module-binding.json")
    functions = files["lean/emitted/Funs.lean"]
    assert module["Funs"]["emitted"] == module["Funs"]["checked"] == binding(functions)
    assert all(f"def {name}".encode() in functions for name in (
        "decimal.Dec.parse_str", "decimal.Dec.from_json", "admit.typecheck.decode_literal"))
    for name in ("NativeDecimalParseGate-conditional-constructor", "NativeDecimalLiteral-composed",
                 "DecimalParseGateAudit", "decimal-parse-gate-fresh-kernel", "wrong-limit-emitted-rebuild",
                 "wrong-limit-digits-build"):
        receipt = obj(f"lean/logs/{name}.json")
        assert receipt["exit"] == 0 and receipt["log"] == binding(files[f"lean/logs/{name}.log"])
    for label, source in (("NativeDecimalParseGate-conditional-constructor", "NativeDecimalParseGate"),
                          ("NativeDecimalLiteral-composed", "NativeDecimalLiteral"),
                          ("DecimalParseGateAudit", "DecimalParseGateAudit")):
        assert obj(f"lean/logs/{label}.json")["source"] == binding(files[f"lean/{source}.lean"])
    original = b"if significant > decimal.MAX_DIGITS"
    assert functions.count(original) == 1
    assert obj("lean/logs/wrong-limit-emitted-rebuild.json")["source"] == binding(
        functions.replace(original, b"if significant > 27#usize"))
    for label, diagnostic in (
        ("decimal-parse-gate-substituted-proof", b"declaration type mismatch, 'NativeDecimalLiteral.exactAcceptedFromInput'"),
        ("wrong-limit-rejected-gate", "if 27 < ↑count".encode()),
    ):
        receipt = obj(f"lean/logs/{label}.json")
        output = files[f"lean/logs/{label}.log"]
        assert receipt["exit"] == 1 and receipt["log"] == binding(output) and diagnostic in output
    assert obj("lean/logs/wrong-limit-rejected-gate.json")["source"] == binding(
        files["lean/NativeDecimalParseGate.lean"])
    assert b"Fresh default kernel accepted 4 roots" in files["lean/logs/decimal-parse-gate-fresh-kernel.log"]

    native = obj("native/recursive-native-admission.json")
    assert native["source"]["tree"] == TREE and native["source"]["reference_commit"] == RELEASE
    assert native["tests"]["exit"] == 0
    tests = files["native/recursive-existing-tests.log"]
    assert native["tests"]["log"] == binding(tests)
    assert len(re.findall(rb"test result: ok\. \d+ passed; 0 failed;", tests)) == 8
    general = sum(check["cases"] for check in native["comparisons"].values())
    assert general == 356
    direct = obj("native/stage499-universe-comparison.json")
    assert direct["release"] == RELEASE and direct["release_tree"] == RELEASE_TREE
    prior = obj("native/release-native-admission.json")
    assert prior["source"]["commit"] == RELEASE and prior["source"]["tree"] == RELEASE_TREE
    assert prior["binary"] == direct["release_binary"] != direct["candidate_binary"]
    assert direct["corpus"] == binding(files["native/universe-corpus.json"])
    assert direct["expected"] == binding(files["native/universe-expected.json"])
    outcomes = files["native/release-universe.jsonl"]
    assert direct["outcomes"] == binding(outcomes)
    expected = obj("native/universe-expected.json")
    seen = set()
    counts = Counter()
    for line in outcomes.splitlines():
        row = json.loads(line)
        path = row["path"]
        assert path not in seen
        seen.add(path)
        errors = expected[path]
        for key in ("text_admission", "wire_admission"):
            product = row[key]
            report = json.loads(product["report"])
            assert report["errors"] == errors
            assert report["ok"] == (product["module_debug"] is not None) == (not errors)
        counts[errors[0]["code"] if errors else "accepted"] += 1
    assert seen == expected.keys() and len(seen) == direct["cases"] == 168
    assert counts == direct["counts"] == {"accepted": 88, "QUERY_NOT_ALLOWED": 64, "NON_LOCAL_PREDICATE": 16}

    trace = obj("trace/result.json")
    scope = obj("trace/scope.json")
    acquired = obj("trace/whole-acquisition-receipt.json")
    recorded = obj("trace/UniverseTrace499-receipt.json")
    assert trace["source"]["tree"] == acquired["input_tree"] == scope["source"]["tree"] == TREE
    assert acquired["exit"] == 0 and acquired["intermediate"] == trace["input"]
    assert binding(files["trace/UniverseTrace499.llbc"]) == trace["input"]
    assert scope["start_from"] == ["crate::admit::typecheck::universe_use"]
    assert scope["explicit_opaque_items"] == obj("trace/opaque-declarations.json") == []
    capture = obj("trace/UniverseTrace499.llbc")["translated"]
    checked_sources = {item["name"].get("Local"): item["contents"].encode()
                       for item in capture["files"] if item and item["crate_name"] == "behavior_core"}
    for path in ("admit/typecheck.rs", "semantic/expr.rs"):
        assert files[f"trace/{path}"] == checked_sources[f"crates/behavior-core/src/{path}"]
    assert trace["exit"] == recorded["exit"] == 2 and recorded["stop"] is None and not trace["products"]
    stdout = files["trace/UniverseTrace499.stdout"]
    stderr = files["trace/UniverseTrace499.stderr"]
    assert recorded["stdout"] == binding(stdout) and recorded["stderr"] == binding(stderr)
    assert b"ty_regions shouldn't be called on erased or body regions" in stderr
    assert b"behavior_core::semantic::expr::Expr}::children" in stdout
    assert b"y = unsize_cast<alloc::boxed::Box<[&'_ behavior_core::semantic::expr::Expr]>, 2usize>(move x)" in stdout[-5000:]
    with_contract = obj("contract/result.json")
    contract_acquisition = obj("contract/whole-acquisition-receipt.json")
    contract_receipt = obj("contract/RecursiveUniverseContract499-receipt.json")
    contract_scope = obj("contract/scope.json")
    assert with_contract["source"]["tree"] == contract_acquisition["input_tree"] == TREE
    assert contract_acquisition["intermediate"] == with_contract["input"]
    assert contract_scope["start_from"] == ["crate::admit::typecheck::_::expr"]
    assert contract_scope["explicit_opaque_items"][-1] == "crate::admit::typecheck::universe_use"
    assert with_contract["exit"] == contract_receipt["exit"] == 2
    assert not with_contract["products"] and contract_receipt["stop"] is None
    for channel, message in (("stdout", b"PureMicroPassesGeneral.ml, line 2300"),
                             ("stderr", b"simplify_trait_calls_visitor")):
        output = files[f"contract/RecursiveUniverseContract499.{channel}"]
        assert contract_receipt[channel] == binding(output) and message in output
    child = obj("trial500/result.json")
    child_composition = obj("trial500/composition.json")
    child_receipt = obj("trial500/UniverseTrace500-receipt.json")
    child_acquisition = obj("trial500/whole-acquisition-receipt.json")
    assert child["source"]["tree"] == child_composition["tree"] == child_acquisition["input_tree"] == CHILD_TREE
    assert child_composition["previous_trial"] == TREE and child_acquisition["exit"] == 0
    assert binding(files["trial500/UniverseTrace500.llbc"]) == child["input"] == child_acquisition["intermediate"]
    assert child["exit"] == child_receipt["exit"] == 2 and child_receipt["stop"] is None and not child["products"]
    child_scope = obj("trial500/scope.json")
    assert child_scope["start_from"] == scope["start_from"] and child_scope["explicit_opaque_items"] == []
    for channel in ("stdout", "stderr"):
        assert binding(files[f"trial500/UniverseTrace500.{channel}"]) == child_receipt[channel]
    assert b"could not find the information for item 'collect'" in files["trial500/UniverseTrace500.stdout"]
    assert b"ty_regions shouldn't be called" not in files["trial500/UniverseTrace500.stderr"]
    child_native = obj("trial500/recursive-native-admission.json")
    assert child_native["source"]["tree"] == CHILD_TREE and child_native["tests"]["exit"] == 0
    assert child_native["tests"]["log"] == binding(files["trial500/recursive-existing-tests.log"])
    assert sum(check["cases"] for check in child_native["comparisons"].values()) == general
    child_direct = obj("trial500/stage500-universe-comparison.json")
    assert child_direct["candidate_binary"] != direct["candidate_binary"]
    assert {key: value for key, value in child_direct.items() if key != "candidate_binary"} == {
        key: value for key, value in direct.items() if key != "candidate_binary"}
    return {"lean_roots": 4, "lean_controls": 2, "release_comparisons": len(seen),
            "previous_observations": general, "native_suites": 8, "universe_trace_exit": 2,
            "recursive_translation_with_contract_exit": 2, "push_trial_release_comparisons": len(seen),
            "push_trial_trace_exit": 2}


if __name__ == "__main__":
    assert len(sys.argv) == 2, "Pass the path to the published evidence directory"
    print(json.dumps(verify(Path(sys.argv[1])), sort_keys=True))
