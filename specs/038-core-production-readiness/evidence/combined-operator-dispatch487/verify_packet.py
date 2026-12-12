"""Verify the combined operator proofs, native bindings and recursive translation diagnostics."""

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
    assert index["format"] == "core038.combined-operator-dispatch487.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage487.tar.xz.part{number:02}"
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

TRIAL = "80dd1745e50372983e899ccd5f9d15474888846f"
RELEASE = "ae316a7ae4d1e1a6d19cdbce369498aabdff9095"
RUST = "crates/behavior-core/src/admit/typecheck.rs"
ROOTS = {
    "OperatorBranchModel.exactRoutes", "OperatorCoverage.argumentsCovered",
    "OperatorCoverage.countCovered", "CompleteTypePolicy.exactPublicType",
    "DiagnosticReporterProof.exactReporter", "DiagnosticUtf8.roundTrip",
    "OrdinaryDiagnosticReport.exactReport", "OrdinaryDiagnosticClosure.exactOperator",
    "ReferenceDiagnosticClosure.exactReference", "FixedOperatorDiagnostic.exactAppend",
    "FixedOperatorDiagnostic.exactGuard", "FixedOperatorDiagnostic.exactRefusal",
    "CountOperatorResult.exactCount",
}


def verify(root):
    data = unpack(root)

    def read(name):
        return json.loads(data[name])

    def stage(name):
        return read("stage487/" + name)

    def receipt(name, code, module=None):
        log = data[f"stage487/logs/{name}.log"]
        result = stage(f"logs/{name}.json")
        assert result["exit"] == code and result["log"] == binding(log)
        if module:
            assert binding(data[f"stage487/project/{module}.lean"]) == result["source"]
        return log.decode()

    inventory = stage("acquisition-inventory.json")
    acquisition = stage("whole-acquisition-receipt.json")
    result = stage("result.json")
    source = data["prior/stage486/" + RUST]
    assert inventory["source"] == result["source"]["tree"] == acquisition["input_tree"] == TRIAL
    assert inventory["input"] == result["input"] == acquisition["intermediate"]
    assert acquisition["exit"] == result["exit"] == 0 and acquisition["stop"] is None
    assert inventory["source_file"] == binding(source)
    assert set(inventory["bodies"]) == {
        "operator", "finish_operator", "type_error", "type_error_message",
        "diagnostic_text", "diagnostic_operands", "err",
    }
    for name in inventory["bodies"]:
        line = inventory["bodies"][name]["Untagged"]["data"]["beg"]["line"]
        assert source.splitlines()[line - 1].startswith(f"    fn {name}(".encode())
    for name, pin in result["products"].items():
        assert pin == binding(data["stage487/generated/" + name])
    module_pins = stage("complete-module-binding.json")
    assert set(module_pins) == {"TypesExternal", "Types", "FunsExternal", "Funs"}
    for module, pins in module_pins.items():
        template = module + ("_Template" if module.endswith("External") else "") + ".lean"
        assert result["products"][template] == pins["emitted"]
        actual = f"OperatorDiagnostics487/{module}"
        assert binding(data[f"stage487/project/{actual}.lean"]) == pins["checked"]
        receipt(actual.replace("/", "-"), 0, actual)
    functions = data["stage487/generated/Funs.lean"].decode()
    for symbol in ("operator", "finish_operator", "type_error", "relational_allowed", "err"):
        assert re.search(r"^def admit\.typecheck\.Ctx\." + symbol + r"\b", functions, re.M), symbol
    for name, pin in stage("ported-proof-sources.json").items():
        assert pin["checked"] == binding(data[f"stage487/project/{name}.lean"])
        receipt(name, 0, name)

    roots_report = receipt("CombinedOperatorChecks", 0, "CombinedOperatorChecks")
    reported = set(re.findall(r"^'([^']+)' (?:depends on axioms|does not depend on any axioms)", roots_report, re.M))
    assert reported == ROOTS
    accepted = receipt("operator-fresh-kernel", 0)
    assert f"Fresh default kernel accepted {len(ROOTS)} roots" in accepted
    assert "(kernel) declaration type mismatch" in receipt("operator-substituted-proof", 1)
    assert "error:" in receipt("WrongCountGuard", 1, "WrongCountGuard")
    assert "error:" in receipt("WrongOperatorRefusalCode", 1, "WrongOperatorRefusalCode")
    external = set(re.findall(r"^Declared axiom in closure (\S+)$", accepted, re.M))
    assert {name for name in external if name.startswith("admit.typecheck.")} == {
        "admit.typecheck.Ctx.expr", "admit.typecheck.Ctx.query",
    }
    assert not external & {"sorryAx", "Lean.ofReduceBool", "Lean.trustCompiler", "semantic.types.type_of_op"}

    inherited = read("prior/stage486/archive-index.json")
    for name in ("native-diagnostics.json", "reporter-native-admission.json", "reporter-existing-tests.log"):
        assert inherited["files"][f"stage486/{name}"] == binding(data[f"prior/stage486/{name}"])
    native = read("prior/stage486/native-diagnostics.json")
    admission = read("prior/stage486/reporter-native-admission.json")
    assert native["revisions"]["candidate"] == admission["source"]["tree"] == TRIAL
    assert native["revisions"]["release"] == admission["source"]["reference_commit"] == RELEASE
    assert admission["build"]["exit"] == admission["tests"]["exit"] == 0
    assert native["runs"]["candidate"]["oracle_mismatches"] == 0 and native["changed"] == 891
    assert native["runs"]["candidate"]["cases"] == 3960
    comparisons = sum(cell["cases"] for cell in admission["comparisons"].values())
    assert comparisons == 356

    prefix = "recursive488/"
    recursive = read(prefix + "recursive-acquisition-audit.json")
    failure = read(prefix + "result.json")
    capture = read(prefix + "whole-acquisition-receipt.json")
    assert recursive["source"] == failure["source"] == result["source"]
    assert recursive["source_file"] == inventory["source_file"]
    assert recursive["input"] == failure["input"] == capture["intermediate"]
    assert capture["exit"] == 0 and failure["exit"] == 2 and failure["products"] == {}
    log = data[prefix + "RecursiveExpression488.stdout"]
    assert binding(log) == recursive["translation_log"] == read(prefix + "RecursiveExpression488-receipt.json")["stdout"]
    diagnostics = recursive["primary_diagnostics"]
    assert [row["owner"] for row in diagnostics] == ["candidate_arguments_only", "walk", "non_operator", "fold"]
    assert all(row["message"].encode() in log for row in diagnostics)
    for row in diagnostics:
        first, _, last, _ = row["source_span"]
        assert row["source_lines"] == source.decode().splitlines()[first - 1:last]

    return {"roots": len(ROOTS), "recursive_primary_diagnostics": len(diagnostics),
            "native_diagnostic_buffers": 3960, "public_admission_comparisons": comparisons}


if __name__ == "__main__":
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent
    print(json.dumps(verify(root), sort_keys=True))
