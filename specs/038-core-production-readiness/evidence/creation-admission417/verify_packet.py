"""Verify creation-identity admission and the exact lifecycle translation diagnostics."""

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
    assert index["format"] == "core038.creation-admission417.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage417.tar.xz.part{number:02}"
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

    stages = (
        ("408", "ad4bfdf1fcfd08b8a4a7a4b1d40bc55387fe3558", b"lines 2133:16-2142:17"),
        ("411", "80e65d8ebcb1311c87aa78ecf9de6937bd4c8dd5", b"lines 2168:20-2174:21"),
    )
    for stage, tree, span in stages:
        directory = f"stage{stage}/"
        label = f"Lifecycle{stage}"
        acquisition = read(directory + "whole-acquisition-receipt.json")
        translation = read(directory + label + "-receipt.json")
        result = read(directory + "result.json")
        assert result["source"]["tree"] == tree == acquisition["input_tree"]
        assert read(directory + "source-after.json") == {**result["source"], "unchanged": True}
        assert acquisition["exit"] == 0 and result["exit"] == translation["exit"] == 2 and result["products"] == {}
        assert result["input"] == binding(files[directory + label + ".llbc"]) == acquisition["intermediate"]
        assert "-strict-joins" in translation["argv"] and "-warnings-as-errors" in translation["argv"]
        for stream in ("stdout", "stderr"):
            assert translation[stream] == binding(files[directory + label + "." + stream])
        report = files[directory + label + ".stdout"]
        assert b"[\x1b[91mError\x1b[39m] Unimplemented" in report and span in report
        assert b"InterpAbs.ml, line 1474" in report
        ir = read(directory + label + ".llbc")
        assert ir["has_errors"] is False
        options = ir["translated"]["options"]
        assert options["start_from"] == ["crate::admit::typecheck::lifecycle"]
        assert options["opaque"] == ["crate::admit::typecheck::_::expr", "crate::pretty::text"]
        assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
        def name(row):
            return [part["Ident"][0] for part in row["item_meta"]["name"] if "Ident" in part]
        [ctx] = [row for row in ir["translated"]["type_decls"] if row and
                 name(row) == ["behavior_core", "admit", "typecheck", "Ctx"]]
        for opaque in (["behavior_core", "admit", "typecheck", "expr"], ["behavior_core", "pretty", "text"]):
            [declaration] = [row for row in ir["translated"]["fun_decls"] if row and name(row) == opaque]
            assert declaration["body"] == declaration["item_meta"]["opacity"] == "Opaque"
        [inputs, diagnostics] = ctx["generics"]["regions"]
        assert (inputs["index"], inputs["mutability"]) == (0, "Shared")
        assert (diagnostics["index"], diagnostics["mutability"]) == (1, "Mutable")
        fields = {}
        for record in ctx["kind"]["Struct"][:4]:
            region, _, borrow = record["ty"]["Value"][1]["Ref"]
            fields[record["name"]] = (region["Var"]["Free"], borrow)
        assert fields == {"decls": (0, "Shared"), "derived": (0, "Shared"),
                          "scope": (0, "Shared"), "errs": (1, "Mut")}

    native = read("native/lifecycle-native.json")
    assert native["composition"]["tree"] == stages[-1][1]
    reference, candidate = [native["observations"][arm] for arm in ("parent", "candidate")]
    before, after = [files[f"native/{arm}-lifecycle-admission.log"] for arm in ("parent", "candidate")]
    assert before == after and len(after.splitlines()) == reference["cases"] == candidate["cases"] == 150
    assert reference["binary"] != candidate["binary"] and binding(after) == reference["run"]["log"] == candidate["run"]["log"]
    assert reference["run"]["exit"] == candidate["run"]["exit"] == 0
    before, after = [files[f"native/{arm}-identity-boundary.jsonl"] for arm in ("parent", "candidate")]
    assert before == after and len(after.splitlines()) == 10
    identity = read("native/identity-boundary-result.json")
    assert [key for key, values in identity.items() if "RESERVED_NAME" in values] == ["id"]
    for token, count, receipt in (
        ("removal", 6, "removed_branch_observations"),
        ("creation-identity", 9, "creation_identity_observations"),
    ):
        before, after = [files[f"native/{arm}-{token}.log"] for arm in ("reference", "candidate")]
        assert before == after and len(after.splitlines()) == count
        assert native[receipt]["exit"] == 0 and native[receipt]["log"] == binding(after)
    expected = read("native/creation-identity-expected.json")
    actual = {}
    for value in map(json.loads, files["native/candidate-creation-identity.log"].splitlines()):
        diagnostics = json.loads(value["text_admission"]["report"]).get("errors", [])
        actual[value["path"]] = diagnostics
    assert expected == actual
    assert [row["code"] for row in actual["earlier-identity-location"]] == [
        "UNKNOWN_PARAM", "CREATE_INCOMPLETE", "RESERVED_NAME"]
    assert [row["code"] for row in actual["later-identity-location"]] == [
        "CREATE_INCOMPLETE", "RESERVED_NAME", "UNKNOWN_PARAM"]
    tests = files["native/existing-tests.log"]
    assert native["existing_tests"]["exit"] == 0 and native["existing_tests"]["log"] == binding(tests)
    assert re.findall(rb"^test result: ok\. (\d+) passed; 0 failed; 0 ignored", tests, re.M) == [b"5", b"3", b"3"]
    build = files["native/native-build.log"]
    assert native["build"]["exit"] == 0 and native["build"]["log"] == binding(build)
    items = [json.loads(line) for line in build.splitlines() if line.startswith(b"{")]
    [core] = [row for row in items if row.get("reason") == "compiler-artifact" and row["target"]["name"] == "behavior_core"
              and any(value.endswith(".rlib") for value in row["filenames"])]
    assert core["fresh"] is False
    return {"whole_lifecycle_translations_failed": 2, "independent_creation_identity_cases": 9,
            "exact_native_observations": 175, "existing_tests_pass": 11}


if __name__ == "__main__":
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent))
