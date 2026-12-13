"""Verify the payload-field composition and exact native comparison receipts."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile


ROOT = Path(__file__).resolve().parent
DIRECT = "DirectCommandPayloadField645"
TREE = "42a4a2251c4495960628294f214e00fd456de3d0"

def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def members():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.command-payload-field645.v1"
    parts = []
    for row in index["parts"]:
        assert re.fullmatch(r"stage645\.tar\.xz\.part\d\d", row["name"])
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
        ("axiom serde_json.map.Map (K : Type _) (V : Type _) : Type",
         "structure serde_json.map.Map (K : Type u) (V : Type v) where\n  entries : List (K × V)"),
    ):
        assert raw.count(old.encode()) == 1
        raw = raw.replace(old.encode(), new.encode())
    return raw


def main():
    files = members()

    def raw(path):
        return files["payload/" + path]

    def load(path):
        return json.loads(raw(path))

    previous = files["previous/archive-index.json"]
    assert blob(previous) == "30d9e7c16f3c1b0dc551c52a09f440a377abeef6"
    assert json.loads(files["previous/remote-readback.json"])["commit"] == "0f9da61a45a3e425e2572585c530f2731cd94f30"
    for path, entry in (
        ("native-results.json", "field/native/results.json"),
        ("assignment-functions.lean", "assignment/generated/Funs.lean"),
        ("field-functions.lean", "field/generated/Funs.lean"),
    ):
        assert binding(files["previous/" + path]) == json.loads(previous)["files"][entry]
    subject = load("subject.json")
    exact = load("scope.json")
    result = load("result.json")
    assert subject["tree"] == TREE and exact["trial"] == result["trial"] == subject
    acquired = load("CommandPayloadField645-receipt.json")
    emitted = load(DIRECT + "-receipt.json")
    assert acquired["input_tree"] == TREE and acquired["exit"] == emitted["exit"] == result["exit"] == 0
    assert acquired["intermediate"] == result["ir"] == binding(raw("CommandPayloadField645.llbc"))
    assert exact["start_from"] == ["crate::admit::typecheck::command_payload_field"]
    assert exact["opaque"] == ["crate::admit::typecheck::_::expr", "crate::admit::typecheck::store_value"]
    ir = load("CommandPayloadField645.llbc")
    opts = ir["translated"]["options"]
    assert not ir["has_errors"] and opts["start_from"] == exact["start_from"] and opts["opaque"] == exact["opaque"]
    assert not any(opts[key] for key in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for path, item in exact["exact_sources"].items():
        src = raw("source/" + path)
        assert item == {"blob": blob(src), "binding": binding(src)}
        [file] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                  and row["name"].get("Local") == path]
        assert file["contents"].encode() == src
    assert b"def admit.typecheck.command_payload_field\n" in raw("generated/Funs.lean")

    def body(file, name):
        pattern = r"^def " + re.escape(name) + r"(?=\s).*?(?=^/--|^end behavior_core)"
        [match] = re.findall(pattern, file.decode(), re.M | re.S)
        return match.encode()

    reused = load("reused-bodies.json")
    assert set(reused) == {
        "wire.Loc.Insts.CoreCloneClone.clone", "admit.AdmissionError.new", "admit.typecheck.Ctx.err",
        "admit.typecheck.command_field_index_loop.body", "admit.typecheck.command_field_index_loop",
        "admit.typecheck.command_field_index",
    }
    for name, receipt in reused.items():
        before = "field" if "command_field_index" in name else "assignment"
        verified = body(files[f"previous/{before}-functions.lean"], name)
        assert verified == body(raw("generated/Funs.lean"), name)
        assert binding(verified) == {key: receipt[key] for key in ("bytes", "sha256")}

    wide = load("result-with-format.json")
    wide_acquisition = load("AssemblyPayloadField645-receipt.json")
    wide_emit = load("DirectAssemblyPayloadField645-receipt.json")
    assert wide["trial"] == subject and wide_acquisition["input_tree"] == TREE and wide_acquisition["exit"] == 0
    assert wide["exit"] == wide_emit["exit"] == 137 and wide["products"] == {}
    assert wide["ir"] == wide_acquisition["intermediate"]
    assert 340 <= wide_emit["wall_seconds"] <= 350
    assert wide_emit["stderr"] == binding(raw("DirectAssemblyPayloadField645.stderr"))
    assert b"165/166" in raw("DirectAssemblyPayloadField645.stderr")

    def compiled(log, source):
        item = load(f"lean/logs/{log}.json")
        assert item["exit"] == 0 and item["source"] == binding(source)
        assert item["log"] == binding(raw(f"lean/logs/{log}.log"))

    for name in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        emitted_name = name + ("_Template" if name.endswith("External") else "") + ".lean"
        before = raw("generated/" + emitted_name)
        assert result["products"][emitted_name] == binding(before)
        lean = raw(f"lean/project/{DIRECT}/{name}.lean")
        assert lean == (map_models(before) if name == "TypesExternal" else before)
        compiled(f"{DIRECT}-{name}", lean)
    for name in ("CommandFieldLookup", "CommandPayloadField", "CommandPayloadFieldChecks"):
        compiled(name, raw(f"lean/project/{name}.lean"))
    assert set(load("lean/axioms.json")) == {
        "CommandFieldLookup.exactFind", "CommandPayloadField.exactSelection", "CommandPayloadField.exactPayloadField",
    }
    assert "sorryAx" not in load("lean/kernel-axioms.json")["closure"]
    for label, status, marker in (
        ("command-payload-kernel", 0, "Fresh default kernel accepted 3 roots"),
        ("command-payload-invalid-proof", 1, "declaration type mismatch, 'CommandPayloadField.exactPayloadField'"),
    ):
        log = raw(f"lean/logs/{label}.log")
        receipt = load(f"lean/logs/{label}.json")
        assert receipt["exit"] == status and receipt["log"] == binding(log) and marker.encode() in log

    native = load("native/results.json")
    older = json.loads(files["previous/native-results.json"])
    assert native["subject"] == subject and native["predecessor"] == older["subject"]
    assert native["build"]["exit"] == native["clippy"]["exit"] == 0
    assert native["clippy"]["log"] == binding(raw("native/locked-clippy.log"))
    assert native["records"].keys() == older["records"].keys()
    assert native["cases"].keys() == older["cases"].keys()
    for label, row in native["records"].items():
        prior = older["records"][label]
        assert row["run"]["exit"] == 0 and row["run"]["log"] == prior["run"]["log"]
        assert row["executable"] != prior["executable"]
    for label, row in native["cases"].items():
        prior = older["cases"][label]
        assert row["run"]["exit"] == 0 and row["run"]["log"] == prior["run"]["log"]
        assert row["inputs"] == prior["inputs"] and row["cases"] == prior["cases"]
    assert sum(row["cases"] for row in native["cases"].values()) == 1787
    tests = raw("native/command-contract-tests.log")
    assert native["command_tests"]["exit"] == 0 and native["command_tests"]["log"] == binding(tests)
    counts = re.findall(rb"test result: ok\. (\d+) passed; 0 failed; 0 ignored;", tests)
    assert sum(map(int, counts)) == native["command_passed"] == 34
    assert b"all_new_semantic_domains_match_an_independent_binary_oracle ... ok" in tests
    mixed = load("mixed-payload-cases/result.json")
    assert mixed["receipts"]["before"]["tree"] == older["subject"]["tree"]
    assert mixed["receipts"]["after"]["tree"] == TREE
    assert mixed["receipts"]["before"]["executable"] != mixed["receipts"]["after"]["executable"]
    for label, receipt in mixed["receipts"].items():
        assert receipt["run"]["exit"] == 0 and receipt["run"]["log"] == binding(raw(f"mixed-payload-cases/{label}.jsonl"))
    output = raw("mixed-payload-cases/after.jsonl")
    assert output == raw("mixed-payload-cases/before.jsonl")
    assert mixed["cases"] == len(output.splitlines()) == 56
    print("Verified three fresh proof roots, six unchanged translations and exact payload field comparisons.")


if __name__ == "__main__":
    main()
