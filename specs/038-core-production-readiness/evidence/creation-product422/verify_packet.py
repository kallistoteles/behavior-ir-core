"""Verify the exact source-bound creation product and scoped native checks."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile


def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def unpack(root):
    index = json.loads((root / "archive-index.json").read_bytes())
    assert index["format"] == "core038.creation-product422.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage422.tar.xz.part{number:02}"
        part = (root / item["name"]).read_bytes()
        assert 0 < len(part) <= 45_000 and binding(part) == item["binding"]
        payload.extend(part)
    assert binding(payload) == index["archive"] and len(payload) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=BytesIO(payload), mode="r:xz") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            assert member.isfile() and member.size <= 32 * 1024**2
            assert not path.is_absolute() and ".." not in path.parts
            assert member.name not in files and member.name in index["files"]
            files[member.name] = archive.extractfile(member).read()
            assert binding(files[member.name]) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files


def verify(root):
    files = unpack(root)

    def read(name):
        return json.loads(files[name])

    subject = {"parent_commit": "ae316a7ae4d1e1a6d19cdbce369498aabdff9095",
               "tree": "7c619517e99ab115720f3f5e4b53e16adcc5eae6"}
    proof = read("rust/result.json")
    acquisition = read("rust/whole-acquisition-receipt.json")
    translation = read("rust/CreationProduct418-receipt.json")
    assert proof["source"] == read("rust/scope.json")["source"] == subject
    assert proof["exit"] == translation["exit"] == acquisition["exit"] == 0
    assert read("rust/source-after.json") == {**subject, "unchanged": True}
    assert proof["input"] == binding(files["rust/CreationProduct418.llbc"]) == acquisition["intermediate"]
    assert "-strict-joins" in translation["argv"] and "-warnings-as-errors" in translation["argv"]
    for stream in ("stdout", "stderr"):
        assert translation[stream] == binding(files[f"rust/CreationProduct418.{stream}"])
    ir = read("rust/CreationProduct418.llbc")
    assert ir["has_errors"] is False
    options = ir["translated"]["options"]
    assert options["start_from"] == ["crate::admit::typecheck::creation_product"]
    expected = ["crate::semantic::expr::clone_expr", "crate::admit::hash::sha256_chunks"]
    assert options["opaque"] == expected and options["include"] == options["exclude"] == []
    assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for item in read("rust/opaque-declarations.json"):
        [declaration] = [row for row in ir["translated"]["fun_decls"] if row and
                         [part["Ident"][0] for part in row["item_meta"]["name"] if "Ident" in part] == item["path"]]
        assert declaration["body"] == declaration["item_meta"]["opacity"] == item["body"] == "Opaque"
    assert len(proof["products"]) == 6
    for name, descriptor in proof["products"].items():
        assert descriptor == binding(files[f"rust/generated/{name}"])
    for name in ("Types", "Funs", "FunsExternal"):
        template = "FunsExternal_Template" if name == "FunsExternal" else name
        assert files[f"lean/project/CreationProduct418/{name}.lean"] == files[f"rust/generated/{template}.lean"]
    modules = [("CreationProduct418-" + name, "CreationProduct418/" + name, 0)
               for name in ("TypesExternal", "Types", "FunsExternal", "Funs")]
    modules += [(name, name, 0) for name in ("EncodingPrimitives", "LifecycleIdentityEncoding", "LifecycleDigestComposition",
                 "LifecycleProjection", "LifecycleFieldSelection", "LifecycleCreationOrder",
                 "CreationProductProof", "CreationProductAxioms")]
    modules += [(name, name, 1) for name in ("WrongProductOrder", "WrongProductHash")]
    for label, module, code in modules:
        stamp = read(f"lean/logs/{label}.json")
        assert stamp["source"] == binding(files[f"lean/project/{module}.lean"])
        assert stamp["log"] == binding(files[f"lean/logs/{label}.log"]) and stamp["exit"] == code
    for label, code, marker in (
        ("product-fresh-kernel", 0, b"Fresh default kernel accepted 1 roots"),
        ("product-substituted-proof", 1, b"(kernel) declaration type mismatch"),
    ):
        stamp = read(f"lean/logs/{label}.json")
        log = files[f"lean/logs/{label}.log"]
        assert stamp["exit"] == code and stamp["log"] == binding(log) and marker in log and b"sorryAx" not in log
    assert b"Selected closure contained 5617 declarations" in files["lean/logs/product-fresh-kernel.log"]
    good = files["lean/project/CreationProductProof.lean"]
    for module, initial, changed in (
        ("WrongProductOrder", "result.fields.val = expectedFields (item.fields.val.drop 1) supplied.val ∧",
         "result.fields.val = (expectedFields (item.fields.val.drop 1) supplied.val).reverse ∧"),
        ("WrongProductHash", "          productFrame entity identity (expectedFields (item.fields.val.drop 1) supplied.val)) ⦄ := by",
         "          productFrame entity identity supplied.val) ⦄ := by"),
    ):
        mutant = files[f"lean/project/{module}.lean"]
        assert good.count(initial.encode()) == 1
        assert good.replace(initial.encode(), changed.encode()).replace(
            b"namespace CreationProductProof", ("namespace " + module).encode()).replace(
            b"end CreationProductProof", ("end " + module).encode()) == mutant
        assert b"Type mismatch" in files[f"lean/logs/{module}.log"] or b"unsolved goals" in files[f"lean/logs/{module}.log"]

    native = read("native/lifecycle-native.json")
    assert native["composition"]["tree"] == "5fe9bd897ac054424a24f24ad63cf6c6fcea3718"
    assert native["composition"]["parent_tree"] == subject["tree"]
    whole = read("whole/result.json")
    whole_receipt = read("whole/Lifecycle420-receipt.json")
    assert whole["source"] == {**subject, "tree": native["composition"]["tree"]}
    assert whole["exit"] == whole_receipt["exit"] == 2 and whole["products"] == {}
    assert whole["input"] == binding(files["whole/Lifecycle420.llbc"])
    for stream in ("stdout", "stderr"):
        assert whole_receipt[stream] == binding(files[f"whole/Lifecycle420.{stream}"])
    assert b"InterpJoin.ml" in files["whole/Lifecycle420.stdout"]
    left, right = [native["observations"][arm] for arm in ("parent", "candidate")]
    before, after = [files[f"native/{arm}-lifecycle-admission.log"] for arm in ("parent", "candidate")]
    assert before == after and len(after.splitlines()) == left["cases"] == right["cases"] == 150
    assert left["binary"] != right["binary"] and binding(after) == left["run"]["log"] == right["run"]["log"]
    assert left["run"]["exit"] == right["run"]["exit"] == 0
    before, after = [files[f"native/{arm}-identity-boundary.jsonl"] for arm in ("parent", "candidate")]
    assert before == after and len(after.splitlines()) == 10
    boundary = read("native/identity-boundary-result.json")
    for (name, codes), line in zip(boundary.items(), after.splitlines(), strict=True):
        errors = json.loads(json.loads(line)["text_admission"]["report"])["errors"]
        assert codes == [error["code"] for error in errors]
        assert ("RESERVED_NAME" in codes) == (name == "id")
    for token, count, receipt in (
        ("removal", 6, "removed_branch_observations"),
        ("creation-identity", 9, "creation_identity_observations"),
    ):
        before, after = [files[f"native/{arm}-{token}.log"] for arm in ("reference", "candidate")]
        assert before == after and len(after.splitlines()) == count
        assert native[receipt]["exit"] == 0 and native[receipt]["log"] == binding(after)
    before, after = [files[f"native/{arm}-lifecycle-identity.jsonl"] for arm in ("release", "candidate")]
    assert before == after and len(after.splitlines()) == 184
    prime = read("native/frozen-identity-result.json")
    assert prime["observations"]["release"]["run"]["log"] == binding(before)
    assert native["lifecycle_identity_observations"]["exit"] == 0
    assert native["lifecycle_identity_observations"]["log"] == binding(after)
    tests = files["native/existing-tests.log"]
    assert native["existing_tests"]["exit"] == 0 and native["existing_tests"]["log"] == binding(tests)
    assert re.findall(rb"^test result: ok\. (\d+) passed; 0 failed; 0 ignored", tests, re.M) == [b"5", b"3", b"3"]
    build = files["native/native-build.log"]
    assert native["build"]["exit"] == 0 and native["build"]["log"] == binding(build)
    items = [json.loads(line) for line in build.splitlines() if line.startswith(b"{")]
    [core] = [row for row in items if row.get("reason") == "compiler-artifact" and row["target"]["name"] == "behavior_core"
              and any(value.endswith(".rlib") for value in row["filenames"])]
    assert core["fresh"] is False
    return {"actual_source_product": subject["tree"], "native_tree": native["composition"]["tree"], "fresh_roots": 1,
            "closure_declarations": 5617, "negative_controls": 3, "native_admission_observations": 175,
            "native_identity_observations": 184, "existing_tests_pass": 11}


if __name__ == "__main__":
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent))
