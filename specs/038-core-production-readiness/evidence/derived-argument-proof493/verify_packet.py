"""Verify the actual derived-argument order, refusal payload and recursive trial results."""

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
    assert index["format"] == "core038.derived-argument-proof493.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage493.tar.xz.part{number:02}"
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

TRIAL = "6d2b4726b693d824ee032cc362ce580571e7ba05"
RECURSIVE = "3147dc2b46f20f6cc8c4792f39b3e5490dbf6779"
SOURCE = "crates/behavior-core/src/admit/typecheck.rs"
ROOTS = {
    "FirstArgumentOrder.none_iff", "FirstArgumentOrder.some_iff",
    "LifecycleParameter.exactNamedParamResult", "FinishTypeCopy.exactType",
    "DerivedTypingEquality.exactEquality", "DerivedArgumentNativeOrder.exactLoop",
    "ExactDerivedArguments.exactStep", "ExactDerivedArguments.exactScan",
    "ExactDerivedArguments.exactNoRefusal", "ExactDerivedArguments.exactFirstRefusal",
}
EXCLUDED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def verify(root):
    data = unpack(root)

    def json_of(name):
        return json.loads(data[name])

    def proof(name):
        return json_of("proof493/" + name)

    def receipt(label, code, module=None):
        value = proof(f"logs/{label}.json")
        log = data[f"proof493/logs/{label}.log"]
        assert value["exit"] == code and value["log"] == binding(log)
        if module:
            assert binding(data[f"proof493/project/{module}.lean"]) == value["source"]
        return log.decode()

    result = proof("result.json")
    source = data["proof493/native/" + SOURCE]
    acquisition = proof("whole-acquisition-receipt.json")
    raw = data["proof493/DerivedArgumentOrder493.llbc"]
    assert acquisition["input_tree"] == result["source"]["tree"] == TRIAL
    assert acquisition["exit"] == result["exit"] == 0 and acquisition["stop"] is None
    assert acquisition["intermediate"] == result["input"] == binding(raw)
    ir = json.loads(raw)["translated"]
    assert ir["options"]["start_from"] == ["crate::admit::typecheck::first_derived_argument_problem"]
    assert not any(ir["options"][key] for key in ("opaque", "include", "exclude", "no_typecheck",
                                               "no_normalize", "skip_borrowck"))
    for entry in filter(None, ir["files"]):
        name = next(iter(entry["name"].values()))
        if isinstance(name, str):
            assert not EXCLUDED.intersection(PurePosixPath(name).parts)
    [native_file] = [entry for entry in ir["files"] if entry and entry["name"].get("Local") == SOURCE]
    assert native_file["contents"].encode() == source
    before, after = proof("source-before.json"), proof("source-after.json")
    assert before["files"][SOURCE] == binding(source)
    assert before["tree"] == after["tree"] == TRIAL and after["unchanged"] is True
    declarations = ("first_derived_argument_problem", "derived_argument_problem", "named_param")
    for name in declarations:
        [line] = [num for num, text in enumerate(source.splitlines(), 1) if re.match(rb"^fn " + name.encode() + rb"[<(]", text)]
        [body] = [item for item in ir["fun_decls"] if item and
            [segment["Ident"][0] for segment in item["item_meta"]["name"] if "Ident" in segment]
            == ["behavior_core", "admit", "typecheck", name]
            and item["item_meta"]["span"]["Untagged"]["data"]["beg"]["line"] == line]
        assert body["item_meta"]["opacity"] == "Transparent" and isinstance(body["body"], dict)
    for name, pins in result["products"].items():
        assert binding(data["proof493/generated/" + name]) == pins
    modules = proof("complete-module-binding.json")
    assert set(modules) == {"TypesExternal", "Types", "FunsExternal", "Funs"}
    for module, pins in modules.items():
        template = module + ("_Template" if module.endswith("External") else "") + ".lean"
        assert result["products"][template] == pins["emitted"]
        actual = f"DerivedArgumentOrder493/{module}"
        assert binding(data[f"proof493/project/{actual}.lean"]) == pins["checked"] == pins["emitted"]
        receipt(actual.replace("/", "-"), 0, actual)
    functions = data["proof493/generated/Funs.lean"].decode()
    for symbol in declarations:
        assert re.search(r"^def admit\.typecheck\." + symbol + r"\b", functions, re.M)

    report = receipt("DerivedArgumentChecks", 0, "DerivedArgumentChecks")
    names = set(re.findall(r"^'([^']+)' (?:depends on axioms|does not depend on any axioms)", report, re.M))
    assert names == ROOTS
    accepted = receipt("derived-fresh-kernel", 0)
    assert f"Fresh default kernel accepted {len(ROOTS)} roots" in accepted
    assert "(kernel) declaration type mismatch" in receipt("derived-substituted-proof", 1)
    assert "error: unsolved goals" in receipt("WrongDerivedSpelling", 1, "WrongDerivedSpelling")
    external = set(re.findall(r"^Declared axiom in closure (\S+)$", accepted, re.M))
    assert not any(name.startswith(("admit.typecheck.", "semantic.types.Type.")) for name in external)
    assert not external & {"sorryAx", "Lean.ofReduceBool", "Lean.trustCompiler"}

    recursive = json_of("recursive493/result.json")
    delta = json_of("recursive493/recursive-translation-delta.json")
    assert recursive["source"]["tree"] == RECURSIVE and recursive["exit"] == delta["exit"] == 2
    assert recursive["products"] == delta["products"] == {}
    assert [item["owner"] for item in delta["primary_diagnostics"]] == ["membership_values", "non_operator"]
    trial_source = data["recursive493/source/" + SOURCE]
    assert binding(trial_source) == delta["source_file"]
    for item in delta["primary_diagnostics"]:
        first, _, last, _ = item["span"]
        assert item["source_lines"] == trial_source.decode().splitlines()[first - 1:last]
    native = json_of("recursive493/recursive-native-admission.json")
    assert native["source"]["tree"] == RECURSIVE and native["tests"]["exit"] == native["build"]["exit"] == 0
    tests = data["recursive493/recursive-existing-tests.log"]
    assert native["tests"]["log"] == binding(tests)
    passed = re.findall(rb"^test result: ok\. (\d+) passed; 0 failed; 0 ignored;", tests, re.M)
    assert len(passed) == 8 and sum(map(int, passed)) == 39
    assert sum(entry["cases"] for entry in native["comparisons"].values()) == 356

    cases = 0
    for name in ("fold-comparison.json", "derived-argument-comparison.json", "query-boundary-comparison.json",
                 "membership-comparison.json"):
        original = json_of("prior492/" + name)
        current = json_of("recursive493/" + name)
        assert current["candidate_binary"] != original["candidate_binary"]
        for key in ("corpus", "outcomes", "cases"):
            assert current[key] == original[key]
        cases += current["cases"]
    assert cases == 432
    return {"roots": len(ROOTS), "negative_controls": 2, "integrated_release_observations": cases,
            "native_tests": 39, "recursive_primary_diagnostics": 2}


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent
    print(json.dumps(verify(root), sort_keys=True))
