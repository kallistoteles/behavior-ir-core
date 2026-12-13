"""Verify the native representation traversal checks and exact native comparison receipts."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile


ROOT = Path(__file__).resolve().parent
DIRECT = "DirectRepresentationPass651"
TREE = "dcb43b18438cd55115654d8828e7097b636867b9"

def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def members():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.representation-traversal651.v1"
    parts = []
    for row in index["parts"]:
        assert re.fullmatch(r"stage651\.tar\.xz\.part\d\d", row["name"])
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


def models(raw):
    for old, new in (
        ("axiom alloc.collections.btree.map.BTreeMap (K : Type _) (V : Type _) (A :\n  Type _) : Type",
         "structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n"
         "  entries : List (K × V)"),
        ("axiom alloc.collections.btree.map.Values (K : Type _) (V : Type _) : Type",
         "structure alloc.collections.btree.map.Values (K : Type u) (V : Type v) where\n"
         "  remaining : List V"),
    ):
        assert raw.count(old.encode()) == 1
        raw = raw.replace(old.encode(), new.encode())
    return raw


def definition(file, name):
    pattern = r"^def " + re.escape(name) + r"(?=\s).*?(?=^/--|^end behavior_core)"
    [match] = re.findall(pattern, file.decode(), re.M | re.S)
    return match.encode()


def main():
    files = members()

    def raw(path):
        return files["representation/" + path]

    def load(path):
        return json.loads(raw(path))

    index = files["previous/archive-index.json"]
    assert blob(index) == "cf1332213a6cbfee855883d60341820119993579"
    previous_native = files["previous/native-results.json"]
    previous_functions = files["previous/Funs.lean"]
    assert binding(previous_native) == json.loads(index)["files"]["creation/native/results.json"]
    assert binding(previous_functions) == json.loads(index)["files"]["creation/generated/Funs.lean"]
    chained = json.loads(files["chained/native/results.json"])
    assert chained["predecessor"] == json.loads(previous_native)["subject"]
    assert chained["subject"] == json.loads(files["chained/subject.json"])
    for variant, marker in (
        ("DirectRepresentationPass650", b"item 'chain'"),
        ("DirectAssemblyRepresentationBoundary650", b"lines 1903:15-1907:9"),
    ):
        text = files[f"chained/{variant}.stdout"]
        receipt = json.loads(files[f"chained/{variant}-receipt.json"])
        assert receipt["exit"] == 2 and receipt["stdout"] == binding(text) and marker in text

    subject = load("subject.json")
    scope = load("scope.json")
    result = load("result.json")
    acquire = load("RepresentationPass651-receipt.json")
    emit = load(DIRECT + "-receipt.json")
    assert subject["tree"] == TREE and scope["trial"] == result["trial"] == subject
    assert acquire["input_tree"] == TREE and acquire["exit"] == emit["exit"] == result["exit"] == 0
    assert acquire["intermediate"] == result["ir"] == binding(raw("RepresentationPass651.llbc"))
    assert scope["start_from"] == ["crate::admit::typecheck::check_representability"]
    assert scope["opaque"] == ["crate::admit::bounds::facts", "crate::admit::typecheck::unrepresentable_store",
                               "crate::semantic::types::_::fmt"]
    ir = load("RepresentationPass651.llbc")
    opts = ir["translated"]["options"]
    assert not ir["has_errors"] and opts["start_from"] == scope["start_from"] and opts["opaque"] == scope["opaque"]
    assert not any(opts[key] for key in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for path, receipt in scope["exact_sources"].items():
        src = raw("source/" + path)
        assert receipt == {"blob": blob(src), "binding": binding(src)}
        [file] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                  and row["name"].get("Local") == path]
        assert file["contents"].encode() == src
    actual = raw("generated/Funs.lean")
    for name in ("record_representation_facts", "creation_store_problem"):
        path = "admit.typecheck." + name
        assert definition(actual, path) == definition(previous_functions, path)
    assert b"def admit.typecheck.check_representability\n" in actual

    def compiled(log, source):
        item = load(f"lean/logs/{log}.json")
        assert item["exit"] == 0 and item["source"] == binding(source)
        assert item["log"] == binding(raw(f"lean/logs/{log}.log"))

    for name in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        product = name + ("_Template" if name.endswith("External") else "") + ".lean"
        generated = raw("generated/" + product)
        assert result["products"][product] == binding(generated)
        lean = raw(f"lean/project/{DIRECT}/{name}.lean")
        assert lean == (models(generated) if name == "TypesExternal" else generated)
        compiled(f"{DIRECT}-{name}", lean)
    for label, name in (
        ("representation-exact-order", "RepresentationConditions"),
        ("representation-declaration-verified", "RepresentationTraversal"),
        ("representation-exact-prefix-proof", "RepresentationPrefix"),
        ("RepresentationPassChecks", "RepresentationPassChecks"),
    ):
        compiled(label, raw(f"lean/project/{name}.lean"))
    assert set(load("lean/axioms.json")) == {
        "RepresentationConditions.exactRecord", "RepresentationConditions.exactPreconditions",
        "RepresentationConditions.exactPostconditions", "RepresentationConditions.exactConditionSequence",
        "RepresentationTraversal.exactValues", "RepresentationTraversal.exactInvariants",
        "RepresentationTraversal.exactGlobalInvariants", "RepresentationTraversal.exactConstraints",
        "RepresentationPrefix.exactDerived", "RepresentationPrefix.exactDeclarationPrefix",
    }
    closure = set(load("lean/kernel-axioms.json")["closure"])
    assert "sorryAx" not in closure and "admit.bounds.facts" in closure
    for label, status, marker in (
        ("representation-pass-kernel", 0, "Fresh default kernel accepted 10 roots"),
        ("representation-pass-invalid-proof", 1, "declaration type mismatch, 'RepresentationPrefix.exactDeclarationPrefix'"),
    ):
        log = raw(f"lean/logs/{label}.log")
        receipt = load(f"lean/logs/{label}.json")
        assert receipt["exit"] == status and receipt["log"] == binding(log) and marker.encode() in log

    native = load("native/results.json")
    assert native["subject"] == subject and native["predecessor"] == chained["subject"]
    assert native["build"]["exit"] == native["clippy"]["exit"] == 0
    assert native["clippy"]["log"] == binding(raw("native/locked-clippy.log"))
    for group in ("records", "cases"):
        assert native[group].keys() == chained[group].keys()
        for label, current in native[group].items():
            previous = chained[group][label]
            assert current["run"]["exit"] == 0 and current["run"]["log"] == previous["run"]["log"]
            if group == "records":
                assert current["executable"] != previous["executable"]
            else:
                assert current["inputs"] == previous["inputs"] and current["cases"] == previous["cases"]
    assert sum(row["cases"] for row in native["cases"].values()) == 1787

    tests = raw("native/command-contract-tests.log")
    assert native["command_tests"]["exit"] == 0 and native["command_tests"]["log"] == binding(tests)
    assert sum(map(int, re.findall(rb"test result: ok\. (\d+) passed; 0 failed; 0 ignored;", tests))) == 41

    directed = load("directed-conditions/result.json")
    inputs = raw("directed-conditions/inputs.json")
    assert directed["inputs_sha256"] == binding(inputs)["sha256"]
    assert directed["cases"] == 6 and directed["diagnostics"] == 15 and directed["distinguishable_reversals"] == 3
    assert directed["runs"]["chained"]["tree"] == chained["subject"]["tree"]
    assert directed["runs"]["sequential"]["tree"] == TREE
    assert directed["runs"]["chained"]["executable_sha256"] != directed["runs"]["sequential"]["executable_sha256"]
    outputs = raw("directed-conditions/sequential.jsonl")
    assert outputs == raw("directed-conditions/chained.jsonl")
    assert all(receipt["output_sha256"] == binding(outputs)["sha256"] for receipt in directed["runs"].values())
    for line, case in zip(outputs.splitlines(), json.loads(inputs), strict=True):
        row = json.loads(line)
        assert row["path"] == case["path"] and row["text_admission"] == row["wire_admission"]
        diagnostics = json.loads(row["text_admission"]["report"])["errors"]
        assert len(diagnostics) == len(case["expected"])
        for diagnostic, label in zip(diagnostics, case["expected"], strict=True):
            assert diagnostic["code"] == "EXACT_BOUND_EXCEEDED"
            assert diagnostic["loc"] == {"file": "condition-order.ir", "line": 45}
            assert ("money" + f" * {label}" * 5 + chr(96)) in diagnostic["message"]
    print("Verified ten fresh proof roots and six complete native diagnostic-order cases.")


if __name__ == "__main__":
    main()
