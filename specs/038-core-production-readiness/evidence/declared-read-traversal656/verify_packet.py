"""Verify the native ordered declared-read checks and exact native comparison receipts."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile


ROOT = Path(__file__).resolve().parent
DIRECT = "DirectDeclaredReadTraversal656"
TREE = "3c14b7cff8de550e0a55e0b789b912331dc601aa"

def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def members():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.declared-read-traversal656.v1"
    parts = []
    for row in index["parts"]:
        assert re.fullmatch(r"stage656\.tar\.xz\.part\d\d", row["name"])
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


def definition(file, name):
    pattern = r"^def " + re.escape(name) + r"(?=\s).*?(?=^/--|^end behavior_core)"
    [match] = re.findall(pattern, file.decode(), re.M | re.S)
    return match.encode()


def module_identity(profile, items):
    kind_order = ("enum", "nominal", "entity", "derived", "invariant", "action", "constraint", "read", "command")
    rows = []
    for label, digest in items.items():
        kind, name = label.split(":", 1)
        assert re.fullmatch(r"sha256:[a-f0-9]{64}", digest)
        rows.append((1 + kind_order.index(kind), name.encode(), bytes.fromhex(digest[7:])))
    rows.sort()
    body = len(rows).to_bytes(4, "big")
    for kind, name, digest in rows:
        body += bytes([kind]) + len(name).to_bytes(4, "big") + name + digest
    tag = b"behavior.module.v2" if profile == "0.8" else b"behavior.module.v1"
    version = (3).to_bytes(4, "big") + b"0.8" if profile == "0.8" else b""
    return "sha256:" + hashlib.sha256(tag + bytes([0]) + version + body).hexdigest()


def main():
    files = members()

    def raw(path):
        return files["traversal/" + path]

    def load(path):
        return json.loads(raw(path))

    index = files["previous/archive-index.json"]
    assert blob(index) == "ca03e9e4c40a83545c06051afd6113c35eebffaf"
    previous_native = files["previous/native-results.json"]
    previous_functions = files["previous/namespace-functions.lean"]
    assert binding(previous_native) == json.loads(index)["files"]["namespace/native/results.json"]
    assert binding(previous_functions) == json.loads(index)["files"]["namespace/generated/Funs.lean"]
    preceding = json.loads(previous_native)
    single = json.loads(files["single/native/results.json"])
    assert single["subject"] == json.loads(files["single/subject.json"])
    assert single["predecessor"] == preceding["subject"]
    single_functions = files["single/generated/Funs.lean"]
    assert json.loads(files["single/result.json"])["products"]["Funs.lean"] == binding(single_functions)
    assert set(json.loads(files["single/lean/axioms.json"])) == {
        "DeclaredReadRegistration.exactFreeName", "DeclaredReadDiagnostics.exactDuplicate",
        "DeclaredReadDiagnostics.exactConflict", "DeclaredReadDiagnostics.exactDeclaredRead",
    }

    subject = load("subject.json")
    scope = load("scope.json")
    result = load("result.json")
    acquire = load("DeclaredReadTraversal656-receipt.json")
    emit = load(DIRECT + "-receipt.json")
    assert subject["tree"] == TREE and scope["trial"] == result["trial"] == subject
    assert acquire["input_tree"] == TREE and acquire["exit"] == emit["exit"] == result["exit"] == 0
    assert acquire["intermediate"] == result["ir"] == binding(raw("DeclaredReadTraversal656.llbc"))
    assert scope["start_from"] == ["crate::admit::typecheck::declared_reads"]
    assert scope["opaque"] == ["crate::admit::typecheck::read_item"]
    ir = load("DeclaredReadTraversal656.llbc")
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
    reused = load("reused-read-bodies.json")
    assert set(reused) == {
        "admit.typecheck.has_action_name_loop.body", "admit.typecheck.has_action_name_loop",
        "admit.typecheck.has_action_name", "admit.typecheck.has_derived_name_loop.body",
        "admit.typecheck.has_derived_name_loop", "admit.typecheck.has_derived_name",
        "admit.typecheck.read_namespace_conflict", "admit.typecheck.admit_declared_read",
    }
    names = json.loads(files["single/reused-read-namespace-bodies.json"])
    for name, receipt in reused.items():
        previous = definition(single_functions, name)
        assert definition(actual, name) == previous
        assert binding(previous) == receipt
        if name != "admit.typecheck.admit_declared_read":
            assert definition(previous_functions, name) == previous and names[name] == receipt
    for name in ("declared_reads_loop.body", "declared_reads_loop", "declared_reads"):
        assert f"def admit.typecheck.{name}\n".encode() in actual

    wide = load("result-with-format.json")
    wide_scope = load("scope-with-format.json")
    wide_acquire = load("AssemblyDeclaredReadTraversal656-receipt.json")
    wide_emit = load("DirectAssemblyDeclaredReadTraversal656-receipt.json")
    assert wide_scope["trial"] == wide["trial"] == subject
    assert {"crate::admit::typecheck::check_representability", "crate::admit::typecheck::declared_reads"} <= set(wide_scope["opaque"])
    assert wide_acquire["input_tree"] == TREE and wide_acquire["exit"] == 0
    assert wide["exit"] == wide_emit["exit"] == 2 and wide["ir"] == wide_acquire["intermediate"]
    assert wide["products"] == {}
    assert b"item 'chain'" in raw("DirectAssemblyDeclaredReadTraversal656.stdout")
    assert b"159/159" in raw("DirectAssemblyDeclaredReadTraversal656.stderr")
    assert wide_emit["stdout"] == binding(raw("DirectAssemblyDeclaredReadTraversal656.stdout"))
    assert wide_emit["stderr"] == binding(raw("DirectAssemblyDeclaredReadTraversal656.stderr"))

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
        ("ReadNamespace", "ReadNamespace"),
        ("DeclaredReadRegistration", "DeclaredReadRegistration"),
        ("declared-read-observable-input", "DeclaredReadDiagnostics"),
        ("declared-reads-exact-traversal", "DeclaredReadTraversal"),
        ("DeclaredReadTraversalChecks", "DeclaredReadTraversalChecks"),
    ):
        compiled(label, raw(f"lean/project/{name}.lean"))
    assert set(load("lean/axioms.json")) == set(json.loads(files["single/lean/axioms.json"])) | {
        "DeclaredReadTraversal.exactNativeTraversal", "DeclaredReadTraversal.exactRegistryCreation",
        "DeclaredReadTraversal.exactObservationFold", "DeclaredReadTraversal.exactDeclaredReads",
    }
    closure = set(load("lean/kernel-axioms.json")["closure"])
    assert "sorryAx" not in closure and "admit.typecheck.read_item" in closure
    for label, status, marker in (
        ("declared-reads-kernel", 0, "Fresh default kernel accepted 8 roots"),
        ("declared-reads-invalid-proof", 1, "declaration type mismatch, 'DeclaredReadTraversal.exactDeclaredReads'"),
    ):
        log = raw(f"lean/logs/{label}.log")
        receipt = load(f"lean/logs/{label}.json")
        assert receipt["exit"] == status and receipt["log"] == binding(log) and marker.encode() in log

    native = load("native/results.json")
    assert native["subject"] == subject and native["predecessor"] == single["subject"]
    assert native["build"]["exit"] == native["clippy"]["exit"] == 0
    assert native["clippy"]["log"] == binding(raw("native/locked-clippy.log"))
    for group in ("records", "cases"):
        assert native[group].keys() == single[group].keys() == preceding[group].keys()
        for label, current in native[group].items():
            previous = single[group][label]
            assert current["run"]["exit"] == 0
            assert current["run"]["log"] == previous["run"]["log"] == preceding[group][label]["run"]["log"]
            if group == "records":
                assert current["executable"] != previous["executable"]
            else:
                assert current["inputs"] == previous["inputs"] and current["cases"] == previous["cases"]
    assert sum(row["cases"] for row in native["cases"].values()) == 1787

    extra = load("native/read-contract-tests.json")
    assert extra["tree"] == TREE
    for run, filename, count in (
        (native["command_tests"], "command-contract-tests.log", 41),
        (extra["run"], "read-contract-tests.log", 40),
    ):
        log = raw("native/" + filename)
        assert run["exit"] == 0 and run["log"] == binding(log)
        assert sum(map(int, re.findall(rb"test result: ok\. (\d+) passed; 0 failed; 0 ignored;", log))) == count

    for scope, count in (("read-registration", 6), ("read-namespace", 16)):
        directory = "directed-" + scope
        directed = load(f"{directory}/result.json")
        inputs = raw(f"{directory}/inputs.json")
        assert directed["inputs"] == binding(inputs)
        expected_before = (preceding["subject"]["tree"] if scope == "read-registration"
                           else "dcb43b18438cd55115654d8828e7097b636867b9")
        assert directed["runs"]["before"]["tree"] == expected_before
        assert directed["runs"]["after"]["tree"] == TREE
        assert directed["runs"]["before"]["executable"] != directed["runs"]["after"]["executable"]
        for label, row in directed["runs"].items():
            assert row["output"] == binding(raw(f"{directory}/{label}.jsonl"))
        observations = raw(f"{directory}/after.jsonl")
        assert observations == raw(f"{directory}/before.jsonl")
        assert directed["cases"] == len(observations.splitlines()) == count
        for line, case in zip(observations.splitlines(), json.loads(inputs), strict=True):
            row = json.loads(line)
            assert row["path"] == case["path"] and row["text_admission"] == row["wire_admission"]
            report = json.loads(row["text_admission"]["report"])
            assert report["errors"] == case["expected"] and report["ok"] == (not case["expected"])
    typed = load("directed-typed-module/result.json")
    oracle = json.loads(files["oracle/typed-products.json"])
    assert typed["original"] == oracle and oracle["items"] == typed["items"] == 474
    original_inputs = files["oracle/typed-module-corpus.json"]
    assert binding(original_inputs) == oracle["corpus"]
    projected = raw("directed-typed-module/reports.json")
    assert binding(projected) == typed["projection"]
    projections = json.loads(projected)
    assert len(projections) == typed["modules"] == oracle["modules"] == 35
    assert typed["runs"]["before"]["tree"] == preceding["subject"]["tree"]
    assert typed["runs"]["after"]["tree"] == TREE
    for run in typed["runs"].values():
        assert run["output"] == oracle["output"]
    entries = json.loads(original_inputs)
    assert [entry["path"] for entry in entries] == list(projections)
    for entry in entries:
        report = projections[entry["path"]]
        profile = json.loads(entry["text"])["ir_version"]
        assert report["ok"] and not report["errors"]
        assert module_identity(profile, report["items"]) == report["behavior_version"]
    assert sum(len(report["items"]) for report in projections.values()) == 474
    print("Verified eight fresh roots, 22 read observations, 35 module identities and 40 read tests.")


if __name__ == "__main__":
    main()
