"""Verify the exact source-bound creation-field translation and native comparisons."""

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
    assert index["format"] == "core038.creation-branches428.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage428.tar.xz.part{number:02}"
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


def check_translation(files, stage, label, roots, expected):
    def read(name):
        return json.loads(files[f"{stage}/{name}"])

    report = read("result.json")
    scope = read("scope.json")
    build = read("whole-acquisition-receipt.json")
    convert = read(label + "-receipt.json")
    source = read("source-before.json")
    assert source["parent_commit"] == report["source"]["parent_commit"]
    assert source["tree"] == build["input_tree"] == report["source"]["tree"]
    assert source["tree"] == read("composition.json")["tree"]
    assert scope["source"] == report["source"]
    assert read("source-after.json") == {**report["source"], "unchanged": True}
    assert build["exit"] == 0 and not build["stop"] and not convert["stop"]
    for stream in ("stdout", "stderr"):
        assert convert[stream] == binding(files[f"{stage}/{label}.{stream}"])
        assert build[stream] == binding(files[f"{stage}/whole-acquisition.{stream}"])
    ir_bytes = files[f"{stage}/{label}.llbc"]
    assert build["intermediate"] == report["input"] == binding(ir_bytes)
    assert all(flag in convert["argv"] for flag in ("-strict-joins", "-warnings-as-errors"))
    ir = json.loads(ir_bytes)
    assert ir["has_errors"] is False
    declarations = ir["translated"]
    options = declarations["options"]
    assert options["start_from"] == roots == scope["start_from"]
    assert options["opaque"] == scope["explicit_opaque_items"]
    assert options["include"] == options["exclude"] == []
    assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    actual = ["::".join(token["Ident"][0] for token in item["item_meta"]["name"] if "Ident" in token)
              for item in declarations["fun_decls"] if item and item["item_meta"]["started_from"]]
    assert sorted(actual) == sorted(name.replace("crate::", "behavior_core::", 1) for name in roots)
    relpath = "crates/behavior-core/src/admit/typecheck.rs"
    [admission] = [item for item in declarations["files"] if item and item["crate_name"] == "behavior_core"
                   and item["name"].get("Local") == relpath]
    assert binding(admission["contents"].encode()) == source["files"][relpath]
    assert report["exit"] == convert["exit"] == expected["exit"]
    if report["exit"] == 0:
        assert report["products"] and "Funs.lean" in report["products"]
        products = {name.split("/")[-1]: binding(data) for name, data in files.items()
                    if name.startswith(f"{stage}/generated/")}
        assert products == report["products"]
    else:
        assert report["products"] == {}
        errors = files[f"{stage}/{label}.stdout"]
        for marker in expected["markers"]:
            assert marker.encode() in errors
    return report["source"]["tree"]


def check_native(files):
    def read(name):
        return json.loads(files["native/" + name])

    native = read("lifecycle-native.json")
    tree = native["composition"]["tree"]
    for name, left, right, count, receipt in (
        ("complete admission", "parent-lifecycle-admission.log", "candidate-lifecycle-admission.log", 150,
         native["observations"]["candidate"]["run"]),
        ("removal", "reference-removal.log", "candidate-removal.log", 6, native["removed_branch_observations"]),
        ("identity diagnostic", "reference-creation-identity.log", "candidate-creation-identity.log", 9,
         native["creation_identity_observations"]),
        ("lifecycle identity", "release-lifecycle-identity.jsonl", "candidate-lifecycle-identity.jsonl", 184,
         native["lifecycle_identity_observations"]),
    ):
        baseline, candidate = [files["native/" + item] for item in (left, right)]
        assert baseline == candidate and len(candidate.splitlines()) == count, name
        assert receipt["exit"] == 0 and receipt["log"] == binding(candidate), name
    runs = native["observations"]
    assert runs["parent"]["binary"] != runs["candidate"]["binary"]
    baseline = files["native/parent-lifecycle-admission.log"]
    assert runs["parent"]["run"]["exit"] == 0 and runs["parent"]["run"]["log"] == binding(baseline)
    assert native["corpus"] == binding(files["native/lifecycle-corpus.json"])
    boundary = files["native/candidate-identity-boundary.jsonl"]
    assert boundary == files["native/parent-identity-boundary.jsonl"] and len(boundary.splitlines()) == 10
    for (name, codes), raw in zip(read("identity-boundary-result.json").items(), boundary.splitlines(), strict=True):
        errors = json.loads(json.loads(raw)["text_admission"]["report"])["errors"]
        assert codes == [error["code"] for error in errors]
        assert ("RESERVED_NAME" in codes) == (name == "id")
    observed = files["native/candidate-creation-identity.log"]
    diagnostics = {row["path"]: json.loads(row["text_admission"]["report"])["errors"]
                   for row in map(json.loads, observed.splitlines())}
    assert len(diagnostics) == 9 and diagnostics == read("creation-identity-expected.json")
    identity = read("frozen-identity-result.json")
    assert identity["observations"]["release"]["run"]["log"] == binding(files["native/release-lifecycle-identity.jsonl"])
    assert identity["corpus"] == binding(files["native/frozen-identity-corpus.json"])
    tests = files["native/existing-tests.log"]
    assert native["existing_tests"]["exit"] == 0 and native["existing_tests"]["log"] == binding(tests)
    assert re.findall(rb"^test result: ok\. (\d+) passed; 0 failed; 0 ignored", tests, re.M) == [b"5", b"3", b"3"]
    build = files["native/native-build.log"]
    assert native["build"]["exit"] == 0 and native["build"]["log"] == binding(build)
    events = [json.loads(line) for line in build.splitlines() if line.startswith(b"{")]
    [core] = [event for event in events if event.get("reason") == "compiler-artifact" and
              event["target"]["name"] == "behavior_core" and any(path.endswith(".rlib") for path in event["filenames"])]
    assert core["fresh"] is False
    assert b"error[E0583]" in files["native/first-attempt/parent-admission_probe082_main-compile.log"]
    return {"tree": tree, "admission_observations": 175, "lifecycle_identity_observations": 184, "existing_tests": 11}


def check_generated_lean(files):
    directory = "lean/project/CreationChecks426/"
    extraction = "stage426/generated/"
    for name in ("Types", "FunsExternal", "Funs"):
        template = name + "_Template" if name.endswith("External") else name
        assert files[directory + name + ".lean"] == files[extraction + template + ".lean"]
    models = files[extraction + "TypesExternal_Template.lean"]
    for original, model in (
        ("axiom serde_json.map.Map (K : Type _) (V : Type _) : Type",
         "structure serde_json.map.Map (K : Type u) (V : Type v) where\n  entries : List (K × V)"),
        ("axiom alloc.collections.btree.map.BTreeMap (K : Type _) (V : Type _) (A :\n  Type _) : Type",
         "structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n  entries : List (K × V)"),
    ):
        assert models.count(original.encode()) == 1
        models = models.replace(original.encode(), model.encode())
    assert files[directory + "TypesExternal.lean"] == models
    for name, code in (("TypesExternal", 0), ("Types", 0), ("FunsExternal", 0), ("Funs", 1)):
        label = f"lean/logs/CreationChecks426-{name}"
        run = json.loads(files[label + ".json"])
        assert run["exit"] == code and run["source"] == binding(files[directory + name + ".lean"])
        assert run["log"] == binding(files[label + ".log"])
    failure = files["lean/logs/CreationChecks426-Funs.log"]
    assert b"digest.core_api.wrapper.CoreWrapper.digest" in failure
    assert b"Unknown constant `behavior_core.semantic.types.Type.Insts.CoreFmtDisplay`" in failure
    assert b"contains a non valid occurrence" in files["lean/unfilled-template/logs/CreationChecks426-Types.log"]


def verify(root):
    files = unpack(root)
    roots = ["crate::admit::typecheck::lifecycle"]
    trees = {}
    for stage, span in ((423, "2210:29-2210:62"), (424, "2212:16-2228:17")):
        trees[stage] = check_translation(files, f"stage{stage}", f"Lifecycle{stage}", roots,
            {"exit": 2, "markers": [f"lines {span}", "aeneas/interp/InterpAbs.ml, line 1474"]})
    trees[427] = check_translation(files, "stage427", "Lifecycle427", roots,
        {"exit": 2, "markers": ["lines 2226:4-2323:5", "aeneas/interp/InterpReduceCollapse.ml, line 1151"]})
    native = check_native(files)
    assert native["tree"] == trees[424]
    roots = ["crate::admit::typecheck::creation_identity", "crate::admit::typecheck::creation_values"]
    scoped = check_translation(files, "stage426", "CreationChecks426", roots, {"exit": 0})
    assert scoped == trees[424]
    check_generated_lean(files)
    return {"whole_function_attempts": trees, "isolated_creation_checks": scoped, "native": native}


if __name__ == "__main__":
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent))
