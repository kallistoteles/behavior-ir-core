"""Verify the native read namespace checks and exact native comparison receipts."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile


ROOT = Path(__file__).resolve().parent
DIRECT = "DirectReadNamespace654"
TREE = "a645778ae5c0489fe2c99d69f10190a59fff2854"

def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def members():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.read-namespace654.v1"
    parts = []
    for row in index["parts"]:
        assert re.fullmatch(r"stage654\.tar\.xz\.part\d\d", row["name"])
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
        ("axiom serde_json.map.Map (K : Type _) (V : Type _) : Type",
         "structure serde_json.map.Map (K : Type u) (V : Type v) where\n  entries : List (K × V)"),
    ):
        assert raw.count(old.encode()) == 1
        raw = raw.replace(old.encode(), new.encode())
    return raw


def main():
    files = members()

    def raw(path):
        return files["namespace/" + path]

    def load(path):
        return json.loads(raw(path))

    index = files["previous/archive-index.json"]
    assert blob(index) == "f4c6ae622dc5a9c7146e9386ec406175ba9028ae"
    previous_native = files["previous/native-results.json"]
    assert binding(previous_native) == json.loads(index)["files"]["representation/native/results.json"]
    preceding = json.loads(previous_native)
    scan = json.loads(files["previous/scan-native-results.json"])
    assert b"ValuesUtils.ml" in files["previous/scan-translation.stdout"]

    subject = load("subject.json")
    scope = load("scope.json")
    result = load("result.json")
    acquire = load("ReadNamespace654-receipt.json")
    emit = load(DIRECT + "-receipt.json")
    assert subject["tree"] == TREE and scope["trial"] == result["trial"] == subject
    assert acquire["input_tree"] == TREE and acquire["exit"] == emit["exit"] == result["exit"] == 0
    assert acquire["intermediate"] == result["ir"] == binding(raw("ReadNamespace654.llbc"))
    assert scope["start_from"] == ["crate::admit::typecheck::read_namespace_conflict"] and not scope["opaque"]
    ir = load("ReadNamespace654.llbc")
    opts = ir["translated"]["options"]
    assert not ir["has_errors"] and opts["start_from"] == scope["start_from"] and opts["opaque"] == []
    assert not any(opts[key] for key in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for path, receipt in scope["exact_sources"].items():
        src = raw("source/" + path)
        assert receipt == {"blob": blob(src), "binding": binding(src)}
        [file] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                  and row["name"].get("Local") == path]
        assert file["contents"].encode() == src
    for name in ("has_action_name", "has_derived_name", "read_namespace_conflict"):
        assert f"def admit.typecheck.{name}\n".encode() in raw("generated/Funs.lean")

    wide = load("result-with-format.json")
    wide_scope = load("scope-with-format.json")
    wide_acquire = load("AssemblyReadNamespace654-receipt.json")
    wide_emit = load("DirectAssemblyReadNamespace654-receipt.json")
    assert wide_scope["trial"] == wide["trial"] == subject
    assert "crate::admit::typecheck::check_representability" in wide_scope["opaque"]
    assert wide_acquire["input_tree"] == TREE and wide_acquire["exit"] == 0
    assert wide["exit"] == wide_emit["exit"] == 2 and wide["products"] == {}
    assert wide["ir"] == wide_acquire["intermediate"]
    assert wide_emit["stdout"] == binding(raw("DirectAssemblyReadNamespace654.stdout"))
    assert wide_emit["stderr"] == binding(raw("DirectAssemblyReadNamespace654.stderr"))
    assert b"lines 1935:4-1960:5" in raw("DirectAssemblyReadNamespace654.stdout")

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
        compiled(f"read-namespace-raw-{name}", lean)
    for label, name in (("read-namespace-exact-priority", "ReadNamespace"),
                        ("ReadNamespaceChecks", "ReadNamespaceChecks")):
        compiled(label, raw(f"lean/project/{name}.lean"))
    assert set(load("lean/axioms.json")) == {
        "ReadNamespace.exactScan", "ReadNamespace.exactActionNames",
        "ReadNamespace.exactDerivedNames", "ReadNamespace.exactPriority",
    }
    assert "sorryAx" not in load("lean/kernel-axioms.json")["closure"]
    for label, status, marker in (
        ("read-namespace-kernel", 0, "Fresh default kernel accepted 4 roots"),
        ("read-namespace-invalid-proof", 1, "declaration type mismatch, 'ReadNamespace.exactPriority'"),
    ):
        log = raw(f"lean/logs/{label}.log")
        receipt = load(f"lean/logs/{label}.json")
        assert receipt["exit"] == status and receipt["log"] == binding(log) and marker.encode() in log

    native = load("native/results.json")
    assert native["subject"] == subject and native["predecessor"] == scan["subject"]
    assert native["build"]["exit"] == native["clippy"]["exit"] == 0
    assert native["clippy"]["log"] == binding(raw("native/locked-clippy.log"))
    for group in ("records", "cases"):
        assert native[group].keys() == scan[group].keys() == preceding[group].keys()
        for label, current in native[group].items():
            previous = scan[group][label]
            assert current["run"]["exit"] == 0
            assert current["run"]["log"] == previous["run"]["log"] == preceding[group][label]["run"]["log"]
            if group == "records":
                assert current["executable"] != previous["executable"]
            else:
                assert current["inputs"] == previous["inputs"] and current["cases"] == previous["cases"]
    assert sum(row["cases"] for row in native["cases"].values()) == 1787

    extra = load("native/read-contract-tests.json")
    failed_setup = load("native/read-contract-tests-missing-python.json")
    assert extra["tree"] == failed_setup["tree"] == TREE
    failed_log = raw("native/read-contract-tests-missing-python.log")
    assert failed_setup["run"]["exit"] == 101 and failed_setup["run"]["log"] == binding(failed_log)
    assert b"No such file or directory" in failed_log
    for run, filename, count in (
        (native["command_tests"], "command-contract-tests.log", 41),
        (extra["run"], "read-contract-tests.log", 40),
    ):
        log = raw("native/" + filename)
        assert run["exit"] == 0 and run["log"] == binding(log)
        assert sum(map(int, re.findall(rb"test result: ok\. (\d+) passed; 0 failed; 0 ignored;", log))) == count

    directed = load("directed-read-namespace/result.json")
    inputs = raw("directed-read-namespace/inputs.json")
    assert directed["inputs"] == binding(inputs)
    assert directed["runs"]["before"]["tree"] == preceding["subject"]["tree"]
    assert directed["runs"]["after"]["tree"] == TREE
    assert directed["runs"]["before"]["executable"] != directed["runs"]["after"]["executable"]
    for label, row in directed["runs"].items():
        assert row["output"] == binding(raw(f"directed-read-namespace/{label}.jsonl"))
    observations = raw("directed-read-namespace/after.jsonl")
    assert observations == raw("directed-read-namespace/before.jsonl")
    assert directed["cases"] == len(observations.splitlines()) == 16
    assert directed["counts"] == {"admitted": 2, "action": 6, "derived": 6,
                                   "duplicate_read": 2, "earlier_duplicate": 4}
    for line, case in zip(observations.splitlines(), json.loads(inputs), strict=True):
        row = json.loads(line)
        assert row["path"] == case["path"] and row["text_admission"] == row["wire_admission"]
        report = json.loads(row["text_admission"]["report"])
        assert report["errors"] == case["expected"] and report["ok"] == (not case["expected"])
    print("Verified four fresh roots, exact public namespace diagnostics and 40 dedicated read tests.")


if __name__ == "__main__":
    main()
