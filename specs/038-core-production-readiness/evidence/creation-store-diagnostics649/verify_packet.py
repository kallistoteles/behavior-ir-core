"""Verify the native creation-store checks and exact native comparison receipts."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile


ROOT = Path(__file__).resolve().parent
DIRECT = "DirectCreationStore649"
TREE = "1cf2ab83a83ea5fce9f44520061b2b5f7f16be7a"

def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def members():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.creation-store-diagnostics649.v1"
    parts = []
    for row in index["parts"]:
        assert re.fullmatch(r"stage649\.tar\.xz\.part\d\d", row["name"])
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


def map_model(raw):
    old = b"axiom alloc.collections.btree.map.BTreeMap (K : Type _) (V : Type _) (A :\n  Type _) : Type"
    new = (b"structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n"
           b"  entries : List (K \xc3\x97 V)")
    assert raw.count(old) == 1
    return raw.replace(old, new)


def main():
    files = members()

    def raw(path):
        return files["creation/" + path]

    def load(path):
        return json.loads(raw(path))

    index = files["previous/archive-index.json"]
    assert blob(index) == "dc46dd0b7c5eccaf03d3ddf2366d60b9686b876f"
    previous_native = files["previous/native-results.json"]
    assert binding(previous_native) == json.loads(index)["files"]["emission/native/results.json"]
    preceding = json.loads(previous_native)
    subject = load("subject.json")
    scope = load("scope.json")
    result = load("result.json")
    acquire = load("CreationStore649-receipt.json")
    emit = load(DIRECT + "-receipt.json")
    assert subject["tree"] == TREE and scope["trial"] == result["trial"] == subject
    assert acquire["input_tree"] == TREE and acquire["exit"] == emit["exit"] == result["exit"] == 0
    assert acquire["intermediate"] == result["ir"] == binding(raw("CreationStore649.llbc"))
    assert scope["start_from"] == ["crate::admit::typecheck::creation_store_problem"]
    assert scope["opaque"] == ["crate::admit::bounds::facts", "crate::admit::typecheck::unrepresentable_store",
                               "crate::semantic::types::_::fmt"]
    ir = load("CreationStore649.llbc")
    opts = ir["translated"]["options"]
    assert not ir["has_errors"] and opts["start_from"] == scope["start_from"] and opts["opaque"] == scope["opaque"]
    assert not any(opts[key] for key in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for path, receipt in scope["exact_sources"].items():
        src = raw("source/" + path)
        assert receipt == {"blob": blob(src), "binding": binding(src)}
        [file] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                  and row["name"].get("Local") == path]
        assert file["contents"].encode() == src

    native_functions = raw("generated/Funs.lean")
    for name in ("record_representation_facts", "creation_store_problem"):
        assert f"def admit.typecheck.{name}\n".encode() in native_functions

    wide = load("result-with-format.json")
    wide_acquire = load("AssemblyCreateStore649-receipt.json")
    wide_emit = load("DirectAssemblyCreateStore649-receipt.json")
    assert wide["trial"] == subject and wide_acquire["input_tree"] == TREE and wide_acquire["exit"] == 0
    assert wide["exit"] == wide_emit["exit"] == 137 and wide["products"] == {}
    assert wide["ir"] == wide_acquire["intermediate"]
    assert wide_emit["stdout"] == binding(raw("DirectAssemblyCreateStore649.stdout"))
    assert wide_emit["stderr"] == binding(raw("DirectAssemblyCreateStore649.stderr"))
    assert b"165/166" in raw("DirectAssemblyCreateStore649.stderr")

    def compiled(log, source):
        item = load(f"lean/logs/{log}.json")
        assert item["exit"] == 0 and item["source"] == binding(source)
        assert item["log"] == binding(raw(f"lean/logs/{log}.log"))

    for name in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        product = name + ("_Template" if name.endswith("External") else "") + ".lean"
        generated = raw("generated/" + product)
        assert result["products"][product] == binding(generated)
        lean = raw(f"lean/project/{DIRECT}/{name}.lean")
        assert lean == (map_model(generated) if name == "TypesExternal" else generated)
        compiled(f"{DIRECT}-{name}", lean)
    for label, name in (("creation-store-source-composition", "CreateStoreDiagnostics"),
                        ("CreationStoreChecks", "CreationStoreChecks")):
        compiled(label, raw(f"lean/project/{name}.lean"))
    assert set(load("lean/axioms.json")) == {
        "CreateStoreDiagnostics.exactFacts", "CreateStoreDiagnostics.exactCreationCheck",
    }
    closure = set(load("lean/kernel-axioms.json")["closure"])
    assert "sorryAx" not in closure
    assert {"admit.bounds.facts", "admit.typecheck.unrepresentable_store"} <= closure
    for label, status, marker in (
        ("creation-store-kernel", 0, "Fresh default kernel accepted 2 roots"),
        ("creation-store-invalid-proof", 1, "declaration type mismatch, 'CreateStoreDiagnostics.exactCreationCheck'"),
    ):
        log = raw(f"lean/logs/{label}.log")
        receipt = load(f"lean/logs/{label}.json")
        assert receipt["exit"] == status and receipt["log"] == binding(log) and marker.encode() in log

    native = load("native/results.json")
    assert native["subject"] == subject and native["predecessor"] == preceding["subject"]
    assert native["build"]["exit"] == native["clippy"]["exit"] == 0
    assert native["clippy"]["log"] == binding(raw("native/locked-clippy.log"))
    for group in ("records", "cases"):
        assert native[group].keys() == preceding[group].keys()
        for label, current in native[group].items():
            previous = preceding[group][label]
            assert current["run"]["exit"] == 0 and current["run"]["log"] == previous["run"]["log"]
            if group == "records":
                assert current["executable"] != previous["executable"]
            else:
                assert current["inputs"] == previous["inputs"] and current["cases"] == previous["cases"]
    assert sum(row["cases"] for row in native["cases"].values()) == 1787

    extra = load("native/create-store-contract-tests.json")
    assert extra["tree"] == TREE
    for run, filename, count in (
        (native["command_tests"], "command-contract-tests.log", 41),
        (extra["run"], "create-store-contract-tests.log", 24),
    ):
        log = raw("native/" + filename)
        assert run["exit"] == 0 and run["log"] == binding(log)
        assert sum(map(int, re.findall(rb"test result: ok\. (\d+) passed; 0 failed; 0 ignored;", log))) == count

    directed = load("directed-creation/result.json")
    assert directed["profile"] == "exact-creation-reports-v1"
    assert directed["inputs"] == binding(raw("directed-creation/inputs.json"))
    assert directed["runs"]["before"]["tree"] == preceding["subject"]["tree"]
    assert directed["runs"]["after"]["tree"] == TREE
    assert directed["runs"]["before"]["executable"] != directed["runs"]["after"]["executable"]
    for label, row in directed["runs"].items():
        assert row["output"] == binding(raw(f"directed-creation/{label}.jsonl"))
    observations = raw("directed-creation/after.jsonl")
    assert observations == raw("directed-creation/before.jsonl")
    assert directed["cases"] == len(observations.splitlines()) == 49
    assert [json.loads(line)["path"] for line in observations.splitlines()] == [
        item["path"] for item in load("directed-creation/inputs.json")
    ]
    assert directed["counts"] == {"admitted": 9, "refused": 40, "immediate_bound": 14, "lossy_create": 56}
    for line in observations.splitlines():
        case = json.loads(line)
        assert case["text_admission"] == case["wire_admission"]
    print("Verified two fresh roots and exact results for 49 directed creation cases.")


if __name__ == "__main__":
    main()
