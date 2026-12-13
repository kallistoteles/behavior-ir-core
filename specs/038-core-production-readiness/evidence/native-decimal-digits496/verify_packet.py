"""Verify the actual decimal digit counting and native compatibility."""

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
    assert index["format"] == "core038.native-decimal-digits496.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage496.tar.xz.part{number:02}"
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

TRIAL = "f4b6a1271eff51c20c375b96a322118a32e9db67"
TRAVERSAL = "b963599e7d5a89189cc9625514ac607778423668"
DECIMAL = "crates/behavior-core/src/decimal.rs"
TYPECHECK = "crates/behavior-core/src/admit/typecheck.rs"
ROOTS = {
    "DecimalDigitSlices.exactCount", "DecimalDigitSlices.countBound", "DecimalDigitSlices.fitsInputLength",
    "NativeDecimalDigits.exactFirstNonzero", "NativeDecimalDigits.exactSignificantLength", "NativeDecimalDigits.exactDigits",
}
SYMBOLS = (
    "decimal.significant_len_loop.body", "decimal.significant_len_loop",
    "decimal.significant_len", "decimal.significant_decimal_digits",
)


def verify(root):
    data = unpack(root)

    def json_of(name):
        return json.loads(data[name])

    def stage(name):
        return json_of("stage496/" + name)

    def proof(name):
        return json_of("proof496/" + name)

    def check_receipt(prefix, label, code, name=None):
        value = json_of(f"{prefix}/logs/{label}.json")
        log = data[f"{prefix}/logs/{label}.log"]
        assert value["exit"] == code and value["log"] == binding(log)
        if name:
            assert binding(data[f"{prefix}/project/{name}.lean"]) == value["source"]
        return log.decode()

    result = proof("result.json")
    acquisition = proof("whole-acquisition-receipt.json")
    source = data["stage496/source/" + DECIMAL]
    raw = data["proof496/MembershipOrder496.llbc"]
    assert acquisition["input_tree"] == result["source"]["tree"] == TRIAL
    assert acquisition["exit"] == result["exit"] == 0 and acquisition["stop"] is None
    assert acquisition["intermediate"] == result["input"] == binding(raw)
    ir = json.loads(raw)["translated"]
    assert ir["options"]["start_from"] == ["crate::admit::typecheck::decode_membership"]
    assert not any(ir["options"][key] for key in ("opaque", "include", "exclude", "no_typecheck",
                                               "no_normalize", "skip_borrowck"))
    [captured] = [entry for entry in ir["files"] if entry and entry["name"].get("Local") == DECIMAL]
    assert captured["contents"].encode() == source
    for name in ("significant_len", "significant_decimal_digits"):
        [line] = [num for num, text in enumerate(source.splitlines(), 1)
                  if text.startswith(f"fn {name}(".encode())]
        [body] = [item for item in ir["fun_decls"] if item and
            [segment["Ident"][0] for segment in item["item_meta"]["name"] if "Ident" in segment]
            == ["behavior_core", "decimal", name]
            and item["item_meta"]["span"]["Untagged"]["data"]["beg"]["line"] == line]
        assert body["item_meta"]["opacity"] == "Transparent" and isinstance(body["body"], dict)
    full = data["proof496/generated/Funs.lean"]
    assert binding(full) == result["products"]["Funs.lean"]
    for name, pins in result["products"].items():
        assert binding(data["proof496/generated/" + name]) == pins
    extracted = data["proof496/project/EmittedDecimalDigits.lean"].decode()
    proof_binding = proof("decimal-extract-binding.json")
    assert binding(extracted.encode()) == proof_binding["checked"]
    assert proof_binding["full_generated"] == binding(full)
    for symbol in SYMBOLS:
        blocks = []
        for content in (full.decode(), extracted):
            [match] = re.finditer(r"(?m)^def " + re.escape(symbol) + r"(?=\s)", content)
            preceding = content.rfind("/--", 0, match.start())
            following = content.find("\n/--", match.start())
            if following < 0:
                following = content.rindex("\nend behavior_core")
            blocks.append(content[preceding:following])
        assert blocks[0] == blocks[1] and binding(blocks[0].encode())["sha256"] == proof_binding["decls"][symbol]
    assert "semantic.types.Type.Insts.CoreFmtDisplay" in check_receipt("proof496", "MembershipOrder496-Funs", 1)
    check_receipt("proof496", "EmittedDecimalDigits", 0, "EmittedDecimalDigits")

    report = check_receipt("proof496", "DecimalDigitChecks", 0, "DecimalDigitChecks")
    names = set(re.findall(r"^'([^']+)' (?:depends on axioms|does not depend on any axioms)", report, re.M))
    assert names == ROOTS
    accepted = check_receipt("proof496", "decimal-fresh-kernel", 0)
    assert f"Fresh default kernel accepted {len(ROOTS)} roots" in accepted
    assert "(kernel) declaration type mismatch" in check_receipt("proof496", "decimal-substituted-proof", 1)
    assert "49#u8" in check_receipt("proof496", "WrongDecimalZero", 1, "WrongDecimalZero")
    external = set(re.findall(r"^Declared axiom in closure (\S+)$", accepted, re.M))
    assert external == {"Classical.choice", "Quot.sound", "propext", "core.str.Str.as_bytes", "core.str.Str.len"}

    display = json_of("display496/scope.json")
    display_result = json_of("display496/result.json")
    assert display_result["exit"] == 0 and display_result["source"]["tree"] == TRIAL
    assert display["explicit_opaque_items"] == ["crate::semantic::types::_::fmt"]
    for name, pins in display_result["products"].items():
        assert binding(data["display496/generated/" + name]) == pins
    checked_modules = json_of("display496/complete-module-binding.json")
    for module, pins in checked_modules.items():
        template = module + ("_Template" if module.endswith("External") else "") + ".lean"
        assert display_result["products"][template] == pins["emitted"]
        actual = f"MembershipDisplay496/{module}"
        assert binding(data[f"display496/project/{actual}.lean"]) == pins["checked"]
        if module != "TypesExternal":
            assert pins["checked"] == pins["emitted"]
        check_receipt("display496", actual.replace("/", "-"), 0, actual)
    check_receipt("display496", "NativeMembershipOrder", 0, "NativeMembershipOrder")
    check_receipt("display496", "NativeDecimalDigits", 0, "NativeDecimalDigits")

    whole = stage("result.json")
    assert whole["source"]["tree"] == TRIAL and whole["exit"] == 2 and whole["products"] == {}
    assert b"ty_regions shouldn't be called on erased or body regions" in data["stage496/RecursiveExpression496.stderr"]
    native = stage("recursive-native-admission.json")
    assert native["source"]["tree"] == TRIAL and native["tests"]["exit"] == native["build"]["exit"] == 0
    tests = data["stage496/recursive-existing-tests.log"]
    assert native["tests"]["log"] == binding(tests)
    passed = re.findall(rb"^test result: ok\. (\d+) passed; 0 failed; 0 ignored;", tests, re.M)
    assert len(passed) == 8 and sum(map(int, passed)) == 39
    assert sum(entry["cases"] for entry in native["comparisons"].values()) == 356

    cases = 0
    for name in ("fold-comparison.json", "rescale-comparison.json", "derived-argument-comparison.json",
                 "membership-comparison.json", "query-boundary-comparison.json"):
        original = json_of("prior495/" + name)
        current = stage(name)
        assert current["candidate_binary"] != original["candidate_binary"]
        for key in ("corpus", "outcomes", "cases"):
            assert current[key] == original[key]
        cases += current["cases"]
    assert cases == 537

    comparison = stage("stage496-decimal-comparison.json")
    expected = stage("decimal-expected.json")
    output = data["stage496/release-decimal.jsonl"]
    assert comparison["corpus"] == binding(data["stage496/decimal-corpus.json"])
    assert comparison["expected"] == binding(data["stage496/decimal-expected.json"])
    assert comparison["outcomes"] == binding(output) and comparison["cases"] == len(expected) == 168
    observed = [json.loads(row) for row in output.splitlines()]
    assert len(observed) == 168 and {row["path"] for row in observed} == expected.keys()
    accepted_cases = 0
    for row in observed:
        expectation = expected[row["path"]]
        for form in ("text_admission", "wire_admission"):
            observation = row[form]
            report = json.loads(observation["report"])
            assert report["ok"] == (observation["module_debug"] is not None) == expectation["accepted"]
            if expectation["accepted"]:
                assert not report["errors"] and report["items"]["derived:measured"]
            else:
                [error] = report["errors"]
                assert error["code"] == "INVALID_LITERAL" and error["loc"] == expectation["loc"]
        accepted_cases += expectation["accepted"]
    assert accepted_cases == comparison["accepted"] == 68
    universe = json_of("trial498/stage498-universe-comparison.json")
    baseline = json_of("trial498/stage496-universe-comparison.json")
    assert universe["outcomes"] == baseline["outcomes"] and universe["cases"] == baseline["cases"] == 168
    assert universe["candidate_binary"] != baseline["candidate_binary"]
    attempt = json_of("trial498/result.json")
    assert attempt["source"]["tree"] == TRAVERSAL and attempt["exit"] == 2 and attempt["products"] == {}
    assert b"ty_regions shouldn't be called on erased or body regions" in data["trial498/RecursiveExpression498.stderr"]
    return {"roots": len(ROOTS), "negative_controls": 2, "integrated_release_observations": cases + len(observed),
            "native_tests": 39, "traversal_observations": 168, "full_recursive_exit": 2}


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent
    print(json.dumps(verify(root), sort_keys=True))
