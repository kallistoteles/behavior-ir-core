"""Verify exact creation-field extraction, proofs and native comparisons."""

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
    assert index["format"] == "core038.creation-order398.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage398.tar.xz.part{number:02}"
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

    source = {"parent_commit": "ae316a7ae4d1e1a6d19cdbce369498aabdff9095",
              "tree": "df4a48f86a4ced29d79b7fc19e15fb1d05d953b3"}
    for stage, label, expected_opaque in (
        ("394", "LifecycleFields394", ["crate::admit::typecheck::_::expr", "crate::pretty::text"]),
        ("396", "LifecycleProjection396", ["crate::semantic::expr::clone_expr"]),
    ):
        directory = f"stage{stage}/"
        receipt = read(directory + label + "-receipt.json")
        acquisition = read(directory + "whole-acquisition-receipt.json")
        output = read(directory + "result.json")
        assert receipt["exit"] == output["exit"] == acquisition["exit"] == 0
        assert output["source"] == read(directory + "scope.json")["source"] == source
        assert read(directory + "source-after.json") == {**source, "unchanged": True}
        assert output["input"] == binding(files[directory + label + ".llbc"]) == acquisition["intermediate"]
        assert "-strict-joins" in receipt["argv"] and "-warnings-as-errors" in receipt["argv"]
        for stream in ("stdout", "stderr"):
            assert receipt[stream] == binding(files[directory + label + "." + stream])
        ir = read(directory + label + ".llbc")
        assert ir["has_errors"] is False
        options = ir["translated"]["options"]
        assert options["opaque"] == expected_opaque and options["include"] == options["exclude"] == []
        assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
        roots = ["crate::admit::typecheck::ordered_creation_fields", "crate::admit::typecheck::creation_field_hashes"]
        if stage == "394":
            roots.insert(0, "crate::admit::typecheck::creation_field")
        assert options["start_from"] == roots
        assert len(output["products"]) == 6
        for name, token in output["products"].items():
            assert token == binding(files[directory + "generated/" + name])
    for name in ("ordered_creation_value", "ordered_creation_fields", "creation_field_hashes"):
        target = re.compile(rb"^def admit\.typecheck\." + name.encode() + rb"[^\n]*\n.*?(?=^/--|^end behavior_core|\Z)", re.M | re.S)
        left, right = [target.findall(files[f"stage{stage}/generated/Funs.lean"]) for stage in ("394", "396")]
        assert len(left) == len(right) == 3 and left == right

    assert read("earlier/389-result.json")["products"] == {}
    assert b"InterpJoin.ml, line 1571" in files["earlier/389-extraction.log"]
    assert read("earlier/390-result.json")["exit"] == 1
    assert b'Name clash detected' in files["earlier/390-extraction.log"] and b"Slice.len" in files["earlier/390-extraction.log"]
    assert read("earlier/394-full-lean.json")["exit"] == 1
    assert b"Could not prove" in files["earlier/394-full-lean.log"] and b"CoreFmtDisplay" in files["earlier/394-full-lean.log"]

    generated = ("TypesExternal", "Types", "FunsExternal", "Funs")
    modules = [("LifecycleProjection396-" + name, "LifecycleProjection396/" + name, 0) for name in generated]
    modules += [(name, name, 0) for name in ("LifecycleProjection", "LifecycleFieldSelection",
                "LifecycleCreationOrder", "LifecycleCreationAxioms")]
    modules += [(name, name, 1) for name in ("WrongLifecycleProjection", "WrongLifecycleCreationOrder")]
    for label, module, code in modules:
        stamp = read(f"lean/logs/{label}.json")
        assert stamp["source"] == binding(files[f"lean/project/{module}.lean"])
        assert stamp["log"] == binding(files[f"lean/logs/{label}.log"]) and stamp["exit"] == code
    for name in ("Funs", "Types"):
        assert files[f"lean/project/LifecycleProjection396/{name}.lean"] == files[f"stage396/generated/{name}.lean"]
    for label, code, marker in (
        ("creation-fresh-kernel", 0, b"Fresh default kernel accepted 3 roots"),
        ("creation-substituted-proof", 1, b"(kernel) declaration type mismatch"),
    ):
        receipt = read(f"lean/logs/{label}.json")
        log = files[f"lean/logs/{label}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log and b"sorryAx" not in log
    closure = re.search(rb"Selected closure contained (\d+) declarations", files["lean/logs/creation-fresh-kernel.log"])
    assert closure is not None
    for name, before, after in (
        ("LifecycleProjection", b"result.val = ordered.val.map fieldHash", b"result.val = (ordered.val.map fieldHash).reverse"),
        ("LifecycleCreationOrder", b"result.val = expectedFields (item.fields.val.drop 1) supplied.val",
         b"result.val = expectedFields item.fields.val supplied.val"),
    ):
        normal = files[f"lean/project/{name}.lean"]
        changed = files[f"lean/project/Wrong{name}.lean"]
        assert normal.count(before) == 1
        assert normal.replace(before, after).replace(("namespace " + name).encode(), ("namespace Wrong" + name).encode()).replace(
            ("end " + name).encode(), ("end Wrong" + name).encode()) == changed
        assert b"Type mismatch" in files[f"lean/logs/Wrong{name}.log"]

    native = read("native/lifecycle-native.json")
    assert native["composition"]["tree"] == source["tree"]
    left, right = [native["observations"][arm] for arm in ("parent", "candidate")]
    before, after = [files[f"native/{arm}-lifecycle-admission.log"] for arm in ("parent", "candidate")]
    assert before == after and len(after.splitlines()) == left["cases"] == right["cases"] == 150
    assert left["binary"] != right["binary"] and binding(after) == left["run"]["log"] == right["run"]["log"]
    assert left["run"]["exit"] == right["run"]["exit"] == 0
    before, after = [files[f"native/{arm}-identity-boundary.jsonl"] for arm in ("parent", "candidate")]
    assert before == after and len(after.splitlines()) == 10
    identity = read("native/identity-boundary-result.json")
    assert [key for key, values in identity.items() if "RESERVED_NAME" in values] == ["id"]
    before, after = [files[f"native/{arm}-removal.log"] for arm in ("reference", "candidate")]
    assert before == after and len(after.splitlines()) == 6 and native["removed_branch_observations"]["log"] == binding(after)
    native_tests = files["native/existing-tests.log"]
    assert native["existing_tests"]["exit"] == 0 and native["existing_tests"]["log"] == binding(native_tests)
    assert re.findall(rb"^test result: ok\. (\d+) passed; 0 failed; 0 ignored", native_tests, re.M) == [b"5", b"3", b"3"]
    build = files["native/native-build.log"]
    assert native["build"]["exit"] == 0 and native["build"]["log"] == binding(build)
    items = [json.loads(line) for line in build.splitlines() if line.startswith(b"{")]
    [core] = [row for row in items if row.get("reason") == "compiler-artifact" and row["target"]["name"] == "behavior_core"
              and any(value.endswith(".rlib") for value in row["filenames"])]
    assert core["fresh"] is False
    return {"actual_extractions": 2, "fresh_lean_roots": 3, "closure_declarations": int(closure.group(1)),
            "negative_controls": 3, "exact_native_observations": 166, "native_existing_tests": 11}


if __name__ == "__main__":
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent))
