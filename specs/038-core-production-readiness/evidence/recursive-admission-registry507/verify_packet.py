"""Verify source-bound recursive output, composed proofs and native observations."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile

TREE = "e7de9cb268ff0fa437a602994c374246eb11cb83"
RELEASE = "ae316a7ae4d1e1a6d19cdbce369498aabdff9095"
RELEASE_TREE = "6380aa7156439f62404ac45faeab2ddeb52e4929"


def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def read_archive(root):
    index = json.loads((root / "archive-index.json").read_bytes())
    assert index["format"] == "core038.recursive-admission-registry507.v1"
    chunks = []
    for number, item in enumerate(index["parts"], 1):
        name = f"stage507.tar.xz.part{number:02}"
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

    for scope, owner in (("whole", "RecursiveExpression507"), ("composed", "OrderedRegistry507")):
        translated = obj(f"{scope}/result.json")
        acquired = obj(f"{scope}/whole-acquisition-receipt.json")
        settings = obj(f"{scope}/scope.json")
        receipt = obj(f"{scope}/{owner}-receipt.json")
        assert translated["source"]["tree"] == acquired["input_tree"] == settings["source"]["tree"] == TREE
        assert translated["input"] == acquired["intermediate"]
        assert translated["exit"] == acquired["exit"] == receipt["exit"] == 0 and receipt["stop"] is None
        assert translated["products"] == {name.removeprefix(f"{scope}/emitted/"): binding(data)
            for name, data in files.items() if name.startswith(f"{scope}/emitted/")}
        outputs = ("TypesExternal", "Types", "FunsExternal", "Funs")
        compiled = obj(f"{scope}/complete-module-binding.json")
        for name in outputs:
            template = name + ("_Template" if name.endswith("External") else "")
            bound = obj(f"{scope}/logs/{owner}-{name}.json")
            assert bound["exit"] == 0
            assert compiled[name]["emitted"] == binding(files[f"{scope}/emitted/{template}.lean"])
            assert compiled[name]["checked"] == bound["source"] == binding(files[f"{scope}/checked/{name}.lean"])
        functions = files[f"{scope}/checked/Funs.lean"]
        added_import = b"public import RecursiveLoopOrder\n"
        assert functions.count(added_import) == 1
        assert functions.replace(added_import, b"") == files[f"{scope}/emitted/Funs.lean"]
        for channel in ("stdout", "stderr"):
            assert receipt[channel] == binding(files[f"{scope}/{owner}.{channel}"])

    broad_definitions = files["whole/emitted/Funs.lean"]
    for name in (b"admit.typecheck.Ctx.expr", b"admit.typecheck.Ctx.operator", b"admit.typecheck.Ctx.query",
                 b"admit.typecheck.Ctx.lambda_body", b"decimal.ascii_decimal_digits", b"admit.typecheck.universe_use"):
        assert b"def " + name + b"\n" in broad_definitions or b"def " + name + b" " in broad_definitions
    reached = {"::".join(entry["path"]) for entry in obj("whole/opaque-declarations.json") if entry["reached"]}
    assert reached == {"behavior_core::semantic::types::fmt", "behavior_core::admit::hash::sha256_chunks"}
    assert obj("composed/scope.json")["explicit_opaque_items"] == ["crate::admit::typecheck::derived_item"]
    raw_ir = files["composed/OrderedRegistry507.llbc"]
    assert binding(raw_ir) == obj("composed/result.json")["input"]
    capture = json.loads(raw_ir)["translated"]
    assert sorted(capture["options"]["start_from"]) == [
        "crate::admit::typecheck::ordered_derived_items", "crate::admit::typecheck::universe_use"]
    local = {item["name"].get("Local"): item["contents"].encode() for item in capture["files"]
             if item and item["crate_name"] == "behavior_core"}
    for path in ("admit/typecheck.rs", "semantic/expr.rs", "wire.rs"):
        assert files[f"source/{path}"] == local[f"crates/behavior-core/src/{path}"]
    for module, label in (("NativeDerivedRegistry", "NativeDerivedRegistry"),
                          ("NativeDerivedIndex", "NativeDerivedIndex"),
                          ("NativeUniverseDeclarationOrder", "NativeUniverseDeclarationOrder"),
                          ("NativeRegisteredUniverse", "registered-universe-checked"),
                          ("RegisteredUniverseChecks", "RegisteredUniverseChecks")):
        receipt = obj(f"proof/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"proof/{module}.lean"])
        assert receipt["log"] == binding(files[f"proof/logs/{label}.log"])
    for label, code, message in (
        ("registered-universe-fresh-kernel", 0, b"Fresh default kernel accepted 11 roots"),
        ("registered-universe-substituted-proof", 1, b"declaration type mismatch, 'NativeRegisteredUniverse.exactRegistryThenTraversal'"),
        ("wrong-registry-refusal-rejected", 1, b"errors = nextErrors"),
    ):
        receipt = obj(f"proof/logs/{label}.json")
        log = files[f"proof/logs/{label}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and message in log
    assert obj("proof/logs/wrong-registry-refusal-rejected.json")["source"] == binding(files["proof/NativeDerivedRegistry.lean"])
    normal = files["composed/checked/Funs.lean"]
    refusal = b"| none => ok (cont (iter1, errs1, derived))"
    assert normal.count(refusal) == 1
    control = obj("proof/logs/wrong-registry-refusal-build.json")
    assert control["exit"] == 0
    assert control["source"] == binding(normal.replace(refusal, refusal.replace(b"errs1", b"errs")))

    native = obj("native/recursive-native-admission.json")
    assert native["source"]["tree"] == TREE and native["source"]["reference_commit"] == RELEASE
    assert native["tests"]["exit"] == 0 and native["tests"]["log"] == binding(files["native/recursive-existing-tests.log"])
    assert len(re.findall(rb"test result: ok\. \d+ passed; 0 failed;", files["native/recursive-existing-tests.log"])) == 8
    previously = sum(check["cases"] for check in native["comparisons"].values())
    assert previously == 356
    for group, base in (("decimal", 496), ("universe", 506)):
        current = obj(f"native/stage507-{group}-comparison.json")
        prior = obj(f"native/stage{base}-{group}-comparison.json")
        assert current["release"] == prior["release"] == RELEASE
        assert current["release_tree"] == prior["release_tree"] == RELEASE_TREE
        assert current["candidate_binary"] != prior["candidate_binary"]
        assert {k: v for k, v in current.items() if k != "candidate_binary"} == {
            k: v for k, v in prior.items() if k != "candidate_binary"}
        assert current["cases"] == 168
    earlier = obj("prior506/result.json")
    earlier_receipt = obj("prior506/RecursiveExpression506-receipt.json")
    assert earlier["exit"] == earlier_receipt["exit"] == 2
    assert not earlier["products"] and earlier_receipt["stop"] is None
    assert earlier_receipt["stdout"] == binding(files["prior506/RecursiveExpression506.stdout"])
    assert b"could not find the information for item 'all'" in files["prior506/RecursiveExpression506.stdout"]
    return {"kernel_roots": 11, "negative_controls": 2, "targeted_release_observations": 336,
            "previous_observations": previously, "rust_suites": 8, "full_compiled_modules": 4,
            "reached_whole_core_boundaries": len(reached)}


if __name__ == "__main__":
    assert len(sys.argv) == 2, "Pass the path to the published evidence directory"
    print(json.dumps(verify(Path(sys.argv[1])), sort_keys=True))
