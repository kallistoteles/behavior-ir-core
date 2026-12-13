"""Verify the actual membership order, exact release observations and compiler exit boundaries."""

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
    assert index["format"] == "core038.native-membership-order495.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage495.tar.xz.part{number:02}"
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
            assert not {"parameters.bin", "compression_prover_key.bin", "core.mir",
                        "feature-before038.json", "protected-source"}.intersection(path.parts)
            assert member.name not in files and member.name in index["files"]
            files[member.name] = archive.extractfile(member).read()
            assert binding(files[member.name]) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files

PROOF_TREE = "afc31c15d22565dde066b4065d2ba5e88a85e46f"
TRIAL_TREE = "e69dfe33cacfab8c686b52c0633f461f523408bd"
RELEASE_TREE = "6380aa7156439f62404ac45faeab2ddeb52e4929"
SOURCE = "crates/behavior-core/src/admit/typecheck.rs"
ROOTS = {
    "MembershipSequence.appendInvariant", "MembershipSequence.accepts", "MembershipSequence.firstRefusal",
    "NativeMembershipOrder.exactOrder", "NativeMembershipOrder.exactSuccess", "NativeMembershipOrder.exactRefusal",
}
EXCLUDED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def verify(root):
    data = unpack(root)

    def json_of(name):
        return json.loads(data[name])

    def proof(name):
        return json_of("proof494/" + name)

    def trial(name):
        return json_of("trial495/" + name)

    def kernel_receipt(label, code, module=None):
        value = proof(f"logs/{label}.json")
        log = data[f"proof494/logs/{label}.log"]
        assert value["exit"] == code and value["log"] == binding(log)
        if module:
            assert binding(data[f"proof494/project/{module}.lean"]) == value["source"]
        return log.decode()

    result = proof("result.json")
    source = data["proof494/native/" + SOURCE]
    acquisition = proof("whole-acquisition-receipt.json")
    raw = data["proof494/MembershipLoop494.llbc"]
    assert acquisition["input_tree"] == result["source"]["tree"] == PROOF_TREE
    assert acquisition["exit"] == result["exit"] == 0 and acquisition["stop"] is None
    assert acquisition["intermediate"] == result["input"] == binding(raw)
    ir = json.loads(raw)["translated"]
    assert ir["options"]["start_from"] == ["crate::admit::typecheck::decode_membership"]
    assert ir["options"]["opaque"] == ["crate::admit::typecheck::decode_literal"]
    assert not any(ir["options"][key] for key in ("include", "exclude", "no_typecheck",
                                               "no_normalize", "skip_borrowck"))
    for entry in filter(None, ir["files"]):
        name = next(iter(entry["name"].values()))
        if isinstance(name, str):
            assert not EXCLUDED.intersection(PurePosixPath(name).parts)
    [native_file] = [entry for entry in ir["files"] if entry and entry["name"].get("Local") == SOURCE]
    assert native_file["contents"].encode() == source
    before, after = proof("source-before.json"), proof("source-after.json")
    assert before["files"][SOURCE] == binding(source)
    assert before["tree"] == after["tree"] == PROOF_TREE and after["unchanged"] is True
    declarations = {"decode_membership": "Transparent", "decode_literal": "Opaque"}
    for name, opacity in declarations.items():
        [line] = [num for num, text in enumerate(source.splitlines(), 1) if text.startswith(f"fn {name}(".encode())]
        [body] = [item for item in ir["fun_decls"] if item and
            [segment["Ident"][0] for segment in item["item_meta"]["name"] if "Ident" in segment]
            == ["behavior_core", "admit", "typecheck", name]
            and item["item_meta"]["span"]["Untagged"]["data"]["beg"]["line"] == line]
        assert body["item_meta"]["opacity"] == opacity
        if opacity == "Transparent":
            assert isinstance(body["body"], dict)
    for name, pins in result["products"].items():
        assert binding(data["proof494/generated/" + name]) == pins
    modules = proof("complete-module-binding.json")
    assert set(modules) == {"TypesExternal", "Types", "FunsExternal", "Funs"}
    for module, pins in modules.items():
        template = module + ("_Template" if module.endswith("External") else "") + ".lean"
        assert result["products"][template] == pins["emitted"]
        actual = f"MembershipLoop494/{module}"
        actual_bytes = data[f"proof494/project/{actual}.lean"]
        assert binding(actual_bytes) == pins["checked"]
        if module == "TypesExternal":
            emitted = data[f"proof494/generated/{template}"]
            abstract = b"axiom serde_json.map.Map (K : Type _) (V : Type _) : Type"
            representation = b"structure serde_json.map.Map (K : Type u) (V : Type v) where\n  entries : List (K \xc3\x97 V)"
            assert emitted.count(abstract) == 1
            abstract_btree = b"axiom alloc.collections.btree.map.BTreeMap (K : Type _) (V : Type _) (A :\n  Type _) : Type"
            representation_btree = (
                "structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n"
                "  entries : List (K × V)"
            ).encode()
            assert emitted.count(abstract_btree) == 1
            assert emitted.replace(abstract, representation).replace(abstract_btree, representation_btree) == actual_bytes
        else:
            assert pins["checked"] == pins["emitted"]
        kernel_receipt(actual.replace("/", "-"), 0, actual)
    functions = data["proof494/generated/Funs.lean"].decode()
    for symbol in ("decode_membership", "decode_membership_loop", "decode_membership_loop.body"):
        assert re.search(r"^def admit\.typecheck\." + re.escape(symbol) + r"\b", functions, re.M)

    report = kernel_receipt("MembershipChecks", 0, "MembershipChecks")
    names = set(re.findall(r"^'([^']+)' (?:depends on axioms|does not depend on any axioms)", report, re.M))
    assert names == ROOTS
    accepted = kernel_receipt("membership-fresh-kernel", 0)
    assert f"Fresh default kernel accepted {len(ROOTS)} roots" in accepted
    assert "(kernel) declaration type mismatch" in kernel_receipt("membership-substituted-proof", 1)
    reverse = kernel_receipt("WrongMembershipOrder", 1, "WrongMembershipOrder")
    assert "error: Type mismatch" in reverse and ".reverse" in reverse
    external = set(re.findall(r"^Declared axiom in closure (\S+)$", accepted, re.M))
    assert {name for name in external if name.startswith("admit.typecheck.")} == {"admit.typecheck.decode_literal"}
    assert not external & {"sorryAx", "Lean.ofReduceBool", "Lean.trustCompiler"}

    raw_literal = json_of("literal494/result.json")
    assert raw_literal["source"]["tree"] == PROOF_TREE and raw_literal["exit"] == 2 and raw_literal["products"] == {}
    missing = data["literal494/MembershipOrder494.stdout"]
    assert b"could not find the information for item 'chain'" in missing and b"decimal.rs" in missing
    decimal_receipt = json_of("literal494/MembershipOrder494-receipt.json")
    assert decimal_receipt["stdout"] == binding(missing) and decimal_receipt["exit"] == 2

    checked = trial("result.json")
    assert checked["exit"] == 2 and checked["products"] == {} and checked["source"]["tree"] == TRIAL_TREE
    acquisition = trial("whole-acquisition-receipt.json")
    assert acquisition["input_tree"] == TRIAL_TREE and acquisition["intermediate"] == checked["input"]
    assert acquisition["exit"] == 0 and acquisition["stop"] is None
    source_pin = trial("source-before.json")["files"][SOURCE]
    assert source_pin == binding(data["trial495/source/" + SOURCE])
    raw_log = data["trial495/RecursiveExpression495.stderr"]
    whole_receipt = trial("RecursiveExpression495-receipt.json")
    assert whole_receipt["exit"] == 2 and whole_receipt["stop"] is None and whole_receipt["stderr"] == binding(raw_log)
    assert b"Failure(\"ty_regions shouldn't be called on erased or body regions\")" in raw_log
    assert b"TypesUtils.ml" in raw_log and b"InterpStatements.assign_to_place" in raw_log
    trace = trial("translator-trace/RecursiveExpression495-receipt.json")
    trace_out = data["trial495/translator-trace/RecursiveExpression495.stdout"]
    trace_err = data["trial495/translator-trace/RecursiveExpression495.stderr"]
    assert trace["exit"] == 2 and trace["stop"] is None
    assert trace["stdout"] == binding(trace_out) and trace["stderr"] == binding(trace_err)
    assert "-sequential" in trace["argv"] and "Translate" in trace["argv"]
    assert b"ty_regions shouldn't be called on erased or body regions" in trace_err
    assert trace_out.decode().rstrip().splitlines()[-1] == "behavior_core::admit::typecheck::universe_use"


    native = trial("recursive-native-admission.json")
    assert native["source"]["tree"] == TRIAL_TREE and native["tests"]["exit"] == native["build"]["exit"] == 0
    tests = data["trial495/recursive-existing-tests.log"]
    assert native["tests"]["log"] == binding(tests)
    passed = re.findall(rb"^test result: ok\. (\d+) passed; 0 failed; 0 ignored;", tests, re.M)
    assert len(passed) == 8 and sum(map(int, passed)) == 39
    assert sum(entry["cases"] for entry in native["comparisons"].values()) == 356

    cases = 0
    for name in ("fold-comparison.json", "derived-argument-comparison.json", "query-boundary-comparison.json",
                 "membership-comparison.json"):
        original = json_of("prior494/" + name)
        current = trial(name)
        assert current["candidate_binary"] != original["candidate_binary"]
        for key in ("corpus", "outcomes", "cases"):
            assert current[key] == original[key]
        cases += current["cases"]
    assert cases == 432

    comparison = trial("stage495-rescale-comparison.json")
    assert comparison["release_tree"] == RELEASE_TREE
    assert comparison["candidate_binary"] == trial("fold-comparison.json")["candidate_binary"]
    corpus = data["trial495/rescale-corpus.json"]
    expected = trial("rescale-expected.json")
    assert comparison["corpus"] == binding(corpus)
    assert {row["path"] for row in json.loads(corpus)} == expected.keys()
    raw_cases = data["trial495/release-rescale.jsonl"]
    assert comparison["outcomes"] == binding(raw_cases)
    assert comparison["expected"] == binding(data["trial495/rescale-expected.json"])
    actual = [json.loads(line) for line in raw_cases.splitlines()]
    assert len(actual) == len(expected) == comparison["cases"] == 105
    assert {row["path"] for row in actual} == expected.keys()
    for row in actual:
        for form in ("text_admission", "wire_admission"):
            observation = row[form]
            report = json.loads(observation["report"])
            assert report["errors"] == expected[row["path"]]
            assert report["ok"] == (observation["module_debug"] is not None) == (not report["errors"])
    return {"roots": len(ROOTS), "negative_controls": 2, "integrated_release_observations": cases + len(actual),
            "native_tests": 39, "full_recursive_exit": 2, "full_literal_exit": 2}


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent
    print(json.dumps(verify(root), sort_keys=True))
