"""Verify the native command emission composition and exact native comparison receipts."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile


ROOT = Path(__file__).resolve().parent
DIRECT = "DirectCommandEmissionComposition648"
TREE = "eb0f94fdfcfc726c7a8845485859650963979705"

def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def members():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.command-emission-assembly648.v1"
    parts = []
    for row in index["parts"]:
        assert re.fullmatch(r"stage648\.tar\.xz\.part\d\d", row["name"])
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


def map_models(raw):
    for old, new in (
        ("axiom alloc.collections.btree.map.BTreeMap (K : Type _) (V : Type _) (A :\n  Type _) : Type",
         "structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n"
         "  entries : List (K × V)"),
        ("axiom alloc.collections.btree.map.Iter (K : Type _) (V : Type _) : Type",
         "structure alloc.collections.btree.map.Iter (K : Type u) (V : Type v) where\n"
         "  remaining : List (K × V)"),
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


def main():
    files = members()

    def raw(path):
        return files["emission/" + path]

    def load(path):
        return json.loads(raw(path))

    def archived(label, sha, entries):
        data = files[f"previous/{label}/archive-index.json"]
        assert blob(data) == sha
        index = json.loads(data)["files"]
        for path, target in entries.items():
            assert binding(files[f"previous/{label}/{path}"]) == index[target]

    archived("framing", "a9e0e34a17cc61cf893c4ebb9a59dac489af7118",
             {"Funs.lean": "framing/generated/Funs.lean"})
    archived("guard", "30d9e7c16f3c1b0dc551c52a09f440a377abeef6",
             {"Funs.lean": "guard/generated/Funs.lean"})
    archived("field", "9a9c941a6c9cb43b5fbc76f5774c2ce5b2005f00",
             {"Funs.lean": "payload/generated/Funs.lean", "native-results.json": "payload/native/results.json"})

    subject = load("subject.json")
    assert subject["tree"] == TREE
    for scope_suffix, name, directory, opaque in (
        ("", "AdmitCommandEmission648", "generated", "sha256_chunks"),
        ("-composition", "CommandEmissionComposition648", "generated-composition", "command_emission"),
    ):
        scope = load(f"scope{scope_suffix}.json")
        result = load(f"result{scope_suffix}.json")
        acquire = load(f"{name}-receipt.json")
        emit = load(f"Direct{name}-receipt.json")
        assert scope["trial"] == result["trial"] == subject and acquire["input_tree"] == TREE
        assert acquire["exit"] == emit["exit"] == result["exit"] == 0
        assert acquire["intermediate"] == result["ir"] == binding(raw(f"{name}.llbc"))
        assert scope["start_from"] == ["crate::admit::typecheck::admit_command_emission"]
        assert scope["opaque"] == [
            "crate::admit::typecheck::_::expr", "crate::admit::typecheck::_::boolean",
            "crate::admit::typecheck::store_value", "crate::admit::hash::expr", f"crate::admit::hash::{opaque}",
        ]
        ir = load(f"{name}.llbc")
        opts = ir["translated"]["options"]
        assert not ir["has_errors"] and opts["start_from"] == scope["start_from"] and opts["opaque"] == scope["opaque"]
        assert not any(opts[key] for key in ("no_typecheck", "no_normalize", "skip_borrowck"))
        for path, receipt in scope["exact_sources"].items():
            src = raw("source/" + path)
            assert receipt == {"blob": blob(src), "binding": binding(src)}
            [file] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                      and row["name"].get("Local") == path]
            assert file["contents"].encode() == src
        for generated in ("Types", "Funs", "TypesExternal_Template", "FunsExternal_Template"):
            assert result["products"][generated + ".lean"] == binding(raw(f"{directory}/{generated}.lean"))

    complete = raw("generated/Funs.lean")
    composition = raw("generated-composition/Funs.lean")
    root = "admit.typecheck.admit_command_emission"
    for suffix in ("", "_loop0", "_loop0.body", "_loop1", "_loop1.body"):
        assert definition(complete, root + suffix) == definition(composition, root + suffix)

    reused = load("reused-bodies.json")
    locations = {
        "integrated639/framing/generated/Funs.lean": "framing",
        "integrated643/command-guard/generated/Funs.lean": "guard",
        "integrated645/command-payload/generated/Funs.lean": "field",
        "integrated647/command-payload-shape/generated-shape/Funs.lean": "shape",
    }
    assert len(reused) == 19
    assert {name.rsplit(".", 1)[-1] for name in reused} >= {"command_emission", "command_guard",
             "command_payload_field", "command_field_index", "check_command_payload_shape"}
    for name, receipt in reused.items():
        label = locations[receipt["location"]]
        preceding = definition(files[f"previous/{label}/Funs.lean"], name)
        assert preceding == definition(complete, name)
        assert receipt["equal"] and receipt["current"] == receipt["reference"] == binding(preceding)
        if label != "framing":
            assert preceding == definition(composition, name)

    wide = load("result-with-format.json")
    acquired = load("AssemblyEmission648-receipt.json")
    emitted = load("DirectAssemblyEmission648-receipt.json")
    assert wide["trial"] == subject and acquired["input_tree"] == TREE and acquired["exit"] == 0
    assert wide["exit"] == emitted["exit"] == 2 and wide["products"] == {}
    assert wide["ir"] == acquired["intermediate"]
    assert emitted["stderr"] == binding(raw("DirectAssemblyEmission648.stderr"))
    assert emitted["stdout"] == binding(raw("DirectAssemblyEmission648.stdout"))
    assert b"lines 1842:12-1856:13" in raw("DirectAssemblyEmission648.stdout")

    def compiled(log, source):
        item = load(f"lean/logs/{log}.json")
        assert item["exit"] == 0 and item["source"] == binding(source)
        assert item["log"] == binding(raw(f"lean/logs/{log}.log"))

    for name in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        emitted_name = name + ("_Template" if name.endswith("External") else "") + ".lean"
        before = raw("generated-composition/" + emitted_name)
        lean = raw(f"lean/project/{DIRECT}/{name}.lean")
        assert lean == (map_models(before) if name == "TypesExternal" else before)
        compiled(f"{DIRECT}-{name}", lean)

    for label, name in (
        ("command-emission-fold-invariants", "CommandEmissionFold"),
        ("command-emission-error-destructuring", "CommandEmissionAssembly"),
        ("CommandEmissionAssemblyChecks", "CommandEmissionAssemblyChecks"),
    ):
        compiled(label, raw(f"lean/project/{name}.lean"))
    assert set(load("lean/axioms.json")) == {
        "CommandEmissionFold.growth", "CommandEmissionFold.exactPayloadStep", "CommandEmissionFold.exactPayloadFold",
        "CommandEmissionFold.exactHashProjection", "CommandEmissionAssembly.exactEmission",
    }
    closure = load("lean/kernel-axioms.json")["closure"]
    assert "sorryAx" not in closure and "admit.hash.command_emission" in closure
    for label, status, marker in (
        ("command-emission-kernel", 0, "Fresh default kernel accepted 5 roots"),
        ("command-emission-invalid-proof", 1, "declaration type mismatch, 'CommandEmissionAssembly.exactEmission'"),
    ):
        log = raw(f"lean/logs/{label}.log")
        receipt = load(f"lean/logs/{label}.json")
        assert receipt["exit"] == status and receipt["log"] == binding(log) and marker.encode() in log

    native = load("native/results.json")
    preceding = json.loads(files["previous/shape/native-results.json"])
    published = json.loads(files["previous/field/native-results.json"])
    assert native["subject"] == subject and native["predecessor"] == preceding["subject"]
    assert native["build"]["exit"] == native["clippy"]["exit"] == 0
    assert native["clippy"]["log"] == binding(raw("native/locked-clippy.log"))
    for group in ("records", "cases"):
        assert native[group].keys() == preceding[group].keys() == published[group].keys()
        for label, row in native[group].items():
            prior = preceding[group][label]
            assert row["run"]["exit"] == 0
            assert row["run"]["log"] == prior["run"]["log"] == published[group][label]["run"]["log"]
            if group == "records":
                assert row["executable"] != prior["executable"]
            else:
                assert row["inputs"] == prior["inputs"] and row["cases"] == prior["cases"]
    assert sum(row["cases"] for row in native["cases"].values()) == 1787

    tests = raw("native/command-contract-tests.log")
    assert native["command_tests"]["exit"] == 0 and native["command_tests"]["log"] == binding(tests)
    counts = re.findall(rb"test result: ok\. (\d+) passed; 0 failed; 0 ignored;", tests)
    assert sum(map(int, counts)) == native["command_passed"] == 41
    assert b"all_new_semantic_domains_match_an_independent_binary_oracle ... ok" in tests
    mixed = load("mixed-payload-cases/result.json")
    assert mixed["receipts"]["before"]["tree"] == preceding["subject"]["tree"]
    assert mixed["receipts"]["after"]["tree"] == TREE
    assert mixed["receipts"]["before"]["executable"] != mixed["receipts"]["after"]["executable"]
    for label, receipt in mixed["receipts"].items():
        assert receipt["run"]["exit"] == 0 and receipt["run"]["log"] == binding(raw(f"mixed-payload-cases/{label}.jsonl"))
    output = raw("mixed-payload-cases/after.jsonl")
    assert output == raw("mixed-payload-cases/before.jsonl")
    assert mixed["cases"] == len(output.splitlines()) == 56
    print("Verified five fresh proof roots, two bound Rust extractions, nineteen reused bodies and exact native outputs.")


if __name__ == "__main__":
    main()
