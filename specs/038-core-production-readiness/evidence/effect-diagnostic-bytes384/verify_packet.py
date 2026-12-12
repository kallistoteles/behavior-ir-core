"""Verify the source-bound effect diagnostics and scoped native checks."""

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
    assert index["format"] == "core038.effect-diagnostic-bytes384.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage384.tar.xz.part{number:02}"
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
            assert member.name not in files and member.name in index["files"]
            files[member.name] = archive.extractfile(member).read()
            assert binding(files[member.name]) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files


def verify(root):
    files = unpack(root)

    def read(name):
        return json.loads(files[name])

    composition = read("rust/composition.json")
    source = {"parent_commit": composition["base"], "tree": composition["tree"]}
    assert composition["parent_tree"] == "c3d819ec9b3b91626dccdcb58bcc9005878cf9eb"
    assert composition["tree"] == "5c931d1e9f20bf4d88e3150387331907cd1e7a59"
    assert read("rust/source-after.json") == {**source, "unchanged": True}
    extracted = read("rust/result.json")
    assert extracted["source"] == source and extracted["exit"] == 0
    assert extracted["input"] == binding(files["rust/effect377.llbc"])
    for label in ("effect377", "whole-acquisition"):
        stamp = read(f"rust/{label}-receipt.json")
        assert stamp["exit"] == 0 and stamp["stop"] is None
        for stream in ("stdout", "stderr"):
            assert stamp[stream] == binding(files[f"rust/{label}.{stream}"])
    ir = read("rust/effect377.llbc")
    assert ir["has_errors"] is False
    options = ir["translated"]["options"]
    assert options["start_from"] == ["crate::admit::typecheck::effect_target"]
    assert options["exclude"] == options["opaque"] == []
    assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for name, pin in extracted["products"].items():
        assert pin == binding(files[f"rust/generated/{name}"])
    for name in ("Funs", "Types"):
        assert files[f"lean/project/Effect377/{name}.lean"] == files[f"rust/generated/{name}.lean"]
    body = files["rust/generated/Funs.lean"]
    assert b"alloc.string.String.push_str" in body
    assert b"def admit.typecheck.effect_target\n" in body and b"alloc.fmt.format" not in body

    matrix = read("native/effect-native-result.json")
    expected = read("native/effect-expectations.json")
    assert expected == matrix["targeted_expected_codes"] and len(expected) == 8
    assert expected["unknown-param-before-id"] == "UNKNOWN_PARAM"
    assert expected["readonly-before-id"] == "EFFECT_ON_READONLY"
    assert expected["valid-effect"] is None
    original, candidate = [matrix["observations"][arm] for arm in ("reference", "candidate")]
    assert original["tree"] == matrix["composition"]["release_tree"]
    assert candidate["tree"] == composition["tree"] and original["tree"] != candidate["tree"]
    assert original["library"] != candidate["library"]
    assert original["admission"]["executable"] != candidate["admission"]["executable"]
    count = 0
    for label, amount in (("admission202", 202), ("graphs512", 512), ("effect8", 8)):
        left, right = [row["admission"]["matrices"][label] for row in (original, candidate)]
        assert left["cases"] == right["cases"] == amount
        assert left["run"]["exit"] == right["run"]["exit"] == 0
        assert left["run"]["log"] == right["run"]["log"]
        count += amount
    left, right = original["arguments"], candidate["arguments"]
    assert left["cases"] == right["cases"] == 46 and left["run"]["exit"] == right["run"]["exit"] == 0
    assert left["run"]["log"] == right["run"]["log"]
    assert count + left["cases"] == matrix["exact_observations"] == 768
    for arm, row in (("reference", original), ("candidate", candidate)):
        log = files[f"native/{arm}-native-build.log"]
        assert row["build"]["exit"] == 0 and row["build"]["log"] == binding(log)
        records = [json.loads(line) for line in log.splitlines() if line.startswith(b"{")]
        [core] = [item for item in records if item.get("reason") == "compiler-artifact" and
                  item["target"]["name"] == "behavior_core" and
                  any(name.endswith(".rlib") for name in item["filenames"])]
        assert core["fresh"] is False
        diagnostics = files[f"native/{arm}-effect8.log"]
        assert binding(diagnostics) == row["admission"]["matrices"]["effect8"]["run"]["log"]
        observed = {}
        for record in map(json.loads, diagnostics.splitlines()):
            errors = json.loads(record["text_admission"]["report"]).get("errors", [])
            assert record["path"] not in observed
            observed[record["path"]] = errors[0]["code"] if errors else None
        assert observed == expected

    for name, code in (("core-tests", 101), ("core-tests-with-python", 0)):
        stamp = read(f"native/{name}.json")
        log = files[f"native/{name}.log"]
        assert stamp["tree"] == composition["tree"]
        assert stamp["result"]["exit"] == code and stamp["result"]["log"] == binding(log)
    assert b"Os { code: 2, kind: NotFound" in files["native/core-tests.log"]
    assert read("native/core-tests-with-python.json")["jsonschema"] == "4.26.0"
    tests = re.findall(rb"^test result: (\w+)\. (\d+) passed; (\d+) failed; (\d+) ignored",
                       files["native/core-tests-with-python.log"], re.M)
    assert len(tests) == 81 and all(result == b"ok" and not int(failed) for result, _, failed, _ in tests)
    assert sum(int(ok) for _, ok, _, _ in tests) == 568
    assert sum(int(ignored) for _, _, _, ignored in tests) == 2

    generated = ("TypesExternal", "Types", "FunsExternal", "Funs")
    modules = [("Effect377-" + name, "Effect377/" + name, 0) for name in generated]
    modules += [(name, name, 0) for name in ("EffectLookupModel", "EffectOrderedScan",
                 "EffectClone", "EffectText", "EffectDiagnostic", "EffectDiagnosticAxioms")]
    modules.append(("WrongEffectDiagnostic", "WrongEffectDiagnostic", 1))
    for label, module, code in modules:
        stamp = read(f"lean/logs/{label}.json")
        assert stamp["source"] == binding(files[f"lean/project/{module}.lean"])
        assert stamp["log"] == binding(files[f"lean/logs/{label}.log"]) and stamp["exit"] == code
    for label, code, marker in (
        ("bytes-fresh-kernel", 0, b"Fresh default kernel accepted 3 roots"),
        ("bytes-substituted-proof", 1, b"(kernel) declaration type mismatch"),
    ):
        stamp = read(f"lean/logs/{label}.json")
        log = files[f"lean/logs/{label}.log"]
        assert stamp["exit"] == code and stamp["log"] == binding(log)
        assert marker in log and b"sorryAx" not in log
    assert b"Selected closure contained 5551 declarations" in files["lean/logs/bytes-fresh-kernel.log"]
    good = files["lean/project/EffectDiagnostic.lean"]
    bad = files["lean/project/WrongEffectDiagnostic.lean"]
    before, after = b'stringBytes "unknown parameter', b'stringBytes "Unknown parameter'
    assert good.count(before) == 1
    assert good.replace(b"namespace EffectDiagnostic", b"namespace WrongEffectDiagnostic").replace(
        b"end EffectDiagnostic", b"end WrongEffectDiagnostic").replace(before, after) == bad
    rejected = files["lean/logs/WrongEffectDiagnostic.log"]
    assert b"Type mismatch" in rejected and before in rejected and after in rejected
    return {"native_exact_observations": 768, "direct_diagnostic_cases": 8, "core_tests_passed": 568,
            "fresh_lean_roots": 3, "lean_declaration_closure": 5551, "negative_controls": 2}


if __name__ == "__main__":
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent))
