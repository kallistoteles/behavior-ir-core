"""Verify the native action identity input checks and exact native comparison receipts."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile


ROOT = Path(__file__).resolve().parent
DIRECT = "DirectActionIdentityInputs657"
TREE = "ebbaa4770c46831314d452f4849a50912bd83114"

def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def members():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.action-identity-inputs657.v1"
    parts = []
    for row in index["parts"]:
        assert re.fullmatch(r"stage657\.tar\.xz\.part\d\d", row["name"])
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


def model(raw):
    old = "axiom alloc.collections.btree.map.BTreeMap (K : Type _) (V : Type _) (A :\n  Type _) : Type"
    new = ("structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n"
           "  entries : List (K × V)")
    assert raw.count(old.encode()) == 1
    return raw.replace(old.encode(), new.encode())


def main():
    files = members()

    def raw(path):
        return files["actions/" + path]

    def load(path):
        return json.loads(raw(path))

    index = files["previous/archive-index.json"]
    assert blob(index) == "0a43208f2d04fe43f327b65d0bb4610075ea85c2"
    retained = json.loads(index)["files"]
    previous_native = files["previous/native-results.json"]
    assert binding(previous_native) == retained["traversal/native/results.json"]
    preceding = json.loads(previous_native)
    last_products = files["previous/typed-module-result.json"]
    last_reports = files["previous/typed-module-reports.json"]
    assert binding(last_products) == retained["traversal/directed-typed-module/result.json"]
    assert binding(last_reports) == retained["traversal/directed-typed-module/reports.json"]

    subject = load("subject.json")
    scope = load("scope.json")
    result = load("result.json")
    acquire = load("ActionIdentityInputs657-receipt.json")
    emit = load(DIRECT + "-receipt.json")
    assert subject["tree"] == TREE and scope["trial"] == result["trial"] == subject
    assert acquire["input_tree"] == TREE and acquire["exit"] == emit["exit"] == result["exit"] == 0
    assert acquire["intermediate"] == result["ir"] == binding(raw("ActionIdentityInputs657.llbc"))
    expected_owners = ["action_effect_hashes", "param_triples", "condition_hashes", "command_hashes"]
    assert scope["start_from"] == ["crate::admit::typecheck::" + name for name in expected_owners]
    assert scope["opaque"] == ["crate::semantic::types::_::clone"]
    ir = load("ActionIdentityInputs657.llbc")
    opts = ir["translated"]["options"]
    assert not ir["has_errors"] and opts["start_from"] == scope["start_from"] and opts["opaque"] == scope["opaque"]
    assert not any(opts[key] for key in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for path, receipt in scope["exact_sources"].items():
        src = raw("source/" + path)
        assert receipt == {"blob": blob(src), "binding": binding(src)}
        [file] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                  and row["name"].get("Local") == path]
        assert file["contents"].encode() == src
    assert all(f"def admit.typecheck.{name}\n".encode() in raw("generated/Funs.lean") for name in expected_owners)

    wide = load("result-with-format.json")
    wide_scope = load("scope-with-format.json")
    wide_acquire = load("AssemblyActionIdentityInputs657-receipt.json")
    wide_emit = load("DirectAssemblyActionIdentityInputs657-receipt.json")
    assert wide_scope["trial"] == wide["trial"] == subject
    assert {"crate::admit::typecheck::check_representability", "crate::admit::typecheck::declared_reads"} <= set(wide_scope["opaque"])
    assert wide_acquire["input_tree"] == TREE and wide_acquire["exit"] == 0
    assert wide["exit"] == wide_emit["exit"] == 2 and wide["ir"] == wide_acquire["intermediate"]
    assert wide["products"] == {}
    assert b"item 'filter'" in raw("DirectAssemblyActionIdentityInputs657.stdout")
    assert b"148/148" in raw("DirectAssemblyActionIdentityInputs657.stderr")
    assert wide_emit["stdout"] == binding(raw("DirectAssemblyActionIdentityInputs657.stdout"))
    assert wide_emit["stderr"] == binding(raw("DirectAssemblyActionIdentityInputs657.stderr"))

    encode = load("result-encoding.json")
    encode_scope = load("scope-encoding.json")
    encode_acquire = load("ActionDomainEncoding657-receipt.json")
    encode_emit = load("DirectActionDomainEncoding657-receipt.json")
    assert encode_scope["trial"] == encode["trial"] == subject
    assert encode_scope["start_from"] == ["crate::admit::hash::action", "crate::admit::hash::action_v2"]
    assert encode_acquire["input_tree"] == TREE and encode_acquire["exit"] == 0
    assert encode["exit"] == encode_emit["exit"] == 2 and encode["ir"] == encode_acquire["intermediate"]
    encoder_stdout = raw("DirectActionDomainEncoding657.stdout")
    assert encode_emit["stdout"] == binding(encoder_stdout)
    assert b"ExactSizeIterator" in encoder_stdout and b"item 'len'" in encoder_stdout
    assert encode_emit["stderr"] == binding(raw("DirectActionDomainEncoding657.stderr"))

    def compiled(log, source):
        item = load(f"lean/logs/{log}.json")
        assert item["exit"] == 0 and item["source"] == binding(source)
        assert item["log"] == binding(raw(f"lean/logs/{log}.log"))

    for name in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        product = name + ("_Template" if name.endswith("External") else "") + ".lean"
        generated = raw("generated/" + product)
        assert result["products"][product] == binding(generated)
        lean = raw(f"lean/project/{DIRECT}/{name}.lean")
        assert lean == (model(generated) if name == "TypesExternal" else generated)
        compiled(f"action-identity-raw-{name}", lean)
    for label, name in (("action-identity-exact-projections", "ActionIdentityInputs"),
                        ("ActionIdentityInputsChecks", "ActionIdentityInputsChecks")):
        compiled(label, raw(f"lean/project/{name}.lean"))
    assert set(load("lean/axioms.json")) == {
        "ActionIdentityInputs.exactProjection", "ActionIdentityInputs.exactParameters",
        "ActionIdentityInputs.exactEffects", "ActionIdentityInputs.exactConditions",
        "ActionIdentityInputs.exactCommands",
    }
    assert "sorryAx" not in set(load("lean/kernel-axioms.json")["closure"])
    for label, status, marker in (
        ("action-inputs-kernel", 0, "Fresh default kernel accepted 5 roots"),
        ("action-inputs-invalid-proof", 1, "declaration type mismatch, 'ActionIdentityInputs.exactEffects'"),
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
    log = raw("native/command-contract-tests.log")
    run = native["command_tests"]
    assert run["exit"] == 0 and run["log"] == binding(log)
    assert sum(map(int, re.findall(rb"test result: ok\. (\d+) passed; 0 failed; 0 ignored;", log))) == 41

    typed = load("directed-typed-module/result.json")
    prior_typed = json.loads(last_products)
    assert typed["original"] == prior_typed["original"] and typed["items"] == prior_typed["items"] == 474
    assert typed["modules"] == prior_typed["modules"] == 35
    assert raw("directed-typed-module/reports.json") == last_reports
    assert typed["projection"] == binding(last_reports)
    assert typed["runs"]["after"]["tree"] == TREE
    for run in typed["runs"].values():
        assert run["output"] == typed["original"]["output"]

    directory = "directed-action-identity"
    directed = load(f"{directory}/result.json")
    inputs = raw(f"{directory}/inputs.json")
    assert directed["inputs"] == binding(inputs)
    assert directed["runs"]["before"]["tree"] == preceding["subject"]["tree"]
    assert directed["runs"]["after"]["tree"] == TREE
    assert directed["runs"]["before"]["executable"] != directed["runs"]["after"]["executable"]
    for label, row in directed["runs"].items():
        assert row["output"] == binding(raw(f"{directory}/{label}.jsonl"))
    observations = raw(f"{directory}/after.jsonl")
    assert observations == raw(f"{directory}/before.jsonl")
    assert directed["cases"] == len(observations.splitlines()) == 18
    cases = json.loads(inputs)
    assert {json.loads(case["text"])["ir_version"] for case in cases} == {"0.7", "0.8"}
    for line, case in zip(observations.splitlines(), cases, strict=True):
        row = json.loads(line)
        assert row["path"] == case["path"] and row["text_admission"] == row["wire_admission"]
        report = json.loads(row["text_admission"]["report"])
        assert report["ok"] and not report["errors"]
        assert report["items"]["action:replace_rows"] == case["action_identity"]
    print("Verified five fresh roots, 18 exact action identities and 35 full module observations.")


if __name__ == "__main__":
    main()
