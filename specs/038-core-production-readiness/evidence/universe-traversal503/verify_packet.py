"""Verify the archived source bindings, native observations and proof receipts."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile

TREE = "08947921bc6994fb6621f34ce88b2954e236687d"
RELEASE = "ae316a7ae4d1e1a6d19cdbce369498aabdff9095"
RELEASE_TREE = "6380aa7156439f62404ac45faeab2ddeb52e4929"


def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def read_archive(root):
    index = json.loads((root / "archive-index.json").read_bytes())
    assert index["format"] == "core038.universe-traversal503.v1"
    chunks = []
    for number, item in enumerate(index["parts"], 1):
        name = f"stage503.tar.xz.part{number:02}"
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

    translated = obj("scope/result.json")
    scoped = obj("scope/scope.json")
    acquired = obj("scope/whole-acquisition-receipt.json")
    assert translated["source"]["tree"] == acquired["input_tree"] == scoped["source"]["tree"] == TREE
    assert translated["exit"] == acquired["exit"] == 0
    assert translated["input"] == acquired["intermediate"] == binding(files["scope/UniverseTrace503.llbc"])
    assert scoped["explicit_opaque_items"] == obj("scope/opaque-declarations.json") == []
    assert scoped["start_from"] == ["crate::admit::typecheck::universe_use"]
    capture = obj("scope/UniverseTrace503.llbc")["translated"]
    local = {item["name"].get("Local"): item["contents"].encode() for item in capture["files"]
             if item and item["crate_name"] == "behavior_core"}
    for path in ("admit/typecheck.rs", "semantic/expr.rs", "decimal.rs"):
        assert files[f"source/{path}"] == local[f"crates/behavior-core/src/{path}"]
    assert translated["products"] == {name.removeprefix("scope/emitted/"): binding(data)
        for name, data in files.items() if name.startswith("scope/emitted/")}
    recorded = obj("scope/UniverseTrace503-receipt.json")
    assert recorded["exit"] == 0 and recorded["stop"] is None
    for channel in ("stdout", "stderr"):
        assert recorded[channel] == binding(files[f"scope/UniverseTrace503.{channel}"])

    checked = obj("proof/complete-module-binding.json")
    for name in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        emitted = name + ("_Template" if name.endswith("External") else "")
        assert checked[name]["emitted"] == binding(files[f"scope/emitted/{emitted}.lean"])
        checked_source = files[f"proof/compiled-source/{name}.lean"]
        assert checked[name]["checked"] == binding(checked_source)
        receipt = obj(f"proof/logs/UniverseTrace503-{name}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(checked_source)
    function_file = files["proof/compiled-source/Funs.lean"]
    added_import = b"public import RecursiveLoopOrder\n"
    assert function_file.count(added_import) == 1
    assert function_file.replace(added_import, b"") == files["scope/emitted/Funs.lean"]
    for name in (b"semantic.expr.Expr.children", b"semantic.expr.QueryNode.bodies",
                 b"semantic.expr.ordered_references", b"admit.typecheck.universe_use_loop.body"):
        assert b"def " + name in function_file
    assert b"alloc.vec.FromIteratorVec.from_iter" in function_file
    for label, module in (("ordered-slice-proof-exact", "OrderedSliceCollection"),
                          ("recursive-loop-order-checked", "RecursiveLoopOrder"),
                          ("native-traversal-order-platform", "NativeTraversalOrder"),
                          ("native-universe-step-qualified", "NativeUniverseStep"),
                          ("TraversalOrderChecks", "TraversalOrderChecks"),
                          ("UniverseStepChecks", "UniverseStepChecks")):
        receipt = obj(f"proof/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"proof/{module}.lean"])
        assert receipt["log"] == binding(files[f"proof/logs/{label}.log"])
    for label, code, message in (
        ("universe-fresh-kernel", 0, b"Fresh default kernel accepted 9 roots"),
        ("universe-substituted-proof", 1, b"declaration type mismatch, 'NativeUniverseStep.exactTop'"),
        ("wrong-order-rejected", 1, b"case mk.Cmp"),
    ):
        receipt = obj(f"proof/logs/{label}.json")
        log = files[f"proof/logs/{label}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and message in log
    assert obj("proof/logs/wrong-order-rejected.json")["source"] == binding(files["proof/NativeTraversalOrder.lean"])
    first = function_file.index(b"  | semantic.expr.ExprKind.Cmp _ a b =>")
    last = function_file.index(b"  | semantic.expr.ExprKind.Arith _ a b =>", first)
    reversed_cmp = function_file[first:last].replace(b"Expr) a", b"Expr) b").replace(b"children b", b"children a")
    compiled_wrong = obj("proof/logs/wrong-order-emitted-build.json")
    assert compiled_wrong["exit"] == 0
    assert compiled_wrong["source"] == binding(function_file[:first] + reversed_cmp + function_file[last:])

    direct = obj("native/stage503-universe-comparison.json")
    assert direct["release"] == RELEASE and direct["release_tree"] == RELEASE_TREE
    assert direct["cases"] == 168 and direct["counts"] == {"accepted": 88, "QUERY_NOT_ALLOWED": 64, "NON_LOCAL_PREDICATE": 16}
    original = obj("native/stage499-universe-comparison.json")
    assert direct["candidate_binary"] != original["candidate_binary"]
    assert {key: value for key, value in direct.items() if key != "candidate_binary"} == {
        key: value for key, value in original.items() if key != "candidate_binary"}
    native = obj("native/recursive-native-admission.json")
    assert native["source"]["tree"] == TREE and native["source"]["reference_commit"] == RELEASE
    assert native["tests"]["exit"] == 0 and native["tests"]["log"] == binding(files["native/recursive-existing-tests.log"])
    assert len(re.findall(rb"test result: ok\. \d+ passed; 0 failed;", files["native/recursive-existing-tests.log"])) == 8
    previously = sum(check["cases"] for check in native["comparisons"].values())
    assert previously == 356
    assert obj("prior501/result.json")["exit"] == 2
    assert obj("prior502/result.json")["exit"] == 0
    assert obj("prior502/scope.json")["explicit_opaque_items"] == ["crate::semantic::expr::ordered_references"]
    full = obj("whole/result.json")
    full_receipt = obj("whole/RecursiveExpression503-receipt.json")
    assert full["source"]["tree"] == TREE and full["exit"] == full_receipt["exit"] == 2
    assert not full["products"] and full_receipt["stop"] is None
    assert "crate::admit::typecheck::universe_use" not in obj("whole/scope.json")["explicit_opaque_items"]
    for channel, message in (("stdout", b"Source: 'crates/behavior-core/src/wire.rs', lines 80:16-80:21"),
                             ("stderr", b"simplify_trait_calls_visitor")):
        log = files[f"whole/RecursiveExpression503.{channel}"]
        assert full_receipt[channel] == binding(log) and message in log
    return {"kernel_roots": 9, "negative_controls": 2, "release_comparisons": direct["cases"],
            "previous_observations": previously, "rust_suites": 8, "scoped_explicit_opaque_items": 0,
            "whole_translation_exit": 2}


if __name__ == "__main__":
    assert len(sys.argv) == 2, "Pass the path to the published evidence directory"
    print(json.dumps(verify(Path(sys.argv[1])), sort_keys=True))
