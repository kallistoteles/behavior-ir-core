"""Verify the exact source-bound lifecycle fold, entry checks and native crate tests."""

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
    assert index["format"] == "core038.creation-storage462.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage462.tar.xz.part{number:02}"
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
    prefix = "stage462/"
    source = json.loads(files["source-binding.json"])
    assert source["actual_source_tree"] == "7b0c0c9079ecf6834dd0a349db79a69521990873"
    def format_arrays(model):
        rows = re.findall(r"Array.make ([0-9]+)#usize\s*\[([^\]]+)\]", model, re.S)
        got = {}
        for length, values in rows:
            data = bytes(map(int, re.findall(r"([0-9]+)#u8", values)))
            if data:
                assert len(data) == int(length)
                got[length] = binding(data)
        return got

    for module, expected in source["layout"].items():
        model = files[f"{prefix}project/{module}.lean"].decode()
        assert format_arrays(model) == expected

    model = files[prefix + "Aeneas-Fmt.lean"]
    assert b"def core.fmt.Arguments : Type := Unit" in model
    assert b"def core.fmt.rt.Argument : Type := Unit" in model
    assert b"fun _ => Result.ok ()" in model

    def receipt(name, code, source=None):
        log = files[f"{prefix}logs/{name}.log"]
        actual = json.loads(files[f"{prefix}logs/{name}.json"])
        assert actual["exit"] == code and actual["log"] == binding(log)
        if source:
            assert actual["source"] == binding(files[f"{prefix}project/{source}.lean"])
        return log.decode()

    for name in ("LifecycleStoreTypes", "LifecycleStoreDecision", "LifecycleStoreConversion",
                 "LifecycleStoreValue", "CreationKnownField", "LifecycleFormattingBoundary"):
        receipt(name, 0, name)
    audit = receipt("CreationStorageProofs", 0, "CreationStorageProofs")
    axioms = re.findall(r"'([^']+)' depends on axioms: \[(.*?)\]", audit, re.S)
    assert [name for name, _ in axioms] == [
    'LifecycleStoreTypes.exactUnitEquality',
    'LifecycleStoreTypes.exactTypeEquality',
    'LifecycleStoreTypes.exactCoercion',
    'LifecycleStoreTypes.exactKeepChoice',
    'LifecycleStoreTypes.exactFixedScale',
    'LifecycleStoreDecision.exactLossIndicator',
    'LifecycleStoreDecision.exactDecision',
    'LifecycleStoreConversion.exactConversion',
    'LifecycleStoreValue.exactStored',
    'CreationKnownField.exactFailedExpression',
    'CreationKnownField.exactStoragePath',
    'CreationKnownField.exactStoredField',
    'LifecycleFormattingBoundary.emittedStoreRenderingErasesInputs',
    'LifecycleFormattingBoundary.emittedFieldNameErasesInputs',
    'LifecycleFormattingBoundary.incompatibleDistinctMessages',
    ]
    declared = {name.strip() for _, axes in axioms for name in axes.split(",")}
    assert "sorryAx" not in declared
    replay = receipt("creation-storage-fresh-kernel", 0)
    leaves = set(re.findall(r"^Declared axiom in closure (\S+)$", replay, re.M))
    assert leaves == declared and "Fresh default kernel accepted 15 roots" in replay
    closure = int(re.search(r"Selected closure contained (\d+) declarations", replay).group(1))
    substitution = receipt("creation-storage-substituted-proof", 1)
    assert "(kernel) declaration type mismatch" in substitution
    controls = ("WrongExactKeep", "WrongFixedScaleLoss", "WrongOptionLiteral")
    for label in controls:
        failure = receipt(label, 1, label).lower()
        assert any(token in failure for token in ("type mismatch", "unsolved goals", "rewrite failed", "`rfl` failed"))

    for mutant, original in (("WrongStorageDiagnostic", "LifecycleStoreDecision"),
                             ("WrongQualifiedField", "CreationKnownField")):
        receipt(mutant, 0, mutant)
        assert format_arrays(files[f"{prefix}project/{mutant}.lean"].decode()) != source["layout"][original]

    native = json.loads(files[prefix + "creation-storage-result.json"])
    assert native["candidate_tree"] == source["actual_source_tree"]
    assert native["reference_tree"] == "6380aa7156439f62404ac45faeab2ddeb52e4929"
    previous = json.loads(files[prefix + "error-buffer-result.json"])
    assert previous["reference_tree"] == native["reference_tree"] and previous["candidate_tree"] == native["candidate_tree"]
    assert native["arms"]["release"]["binary"] != native["arms"]["candidate"]["binary"]
    for name in native["arms"]:
        assert native["arms"][name]["binary"] == previous["arms"][name]["binary"]
    cases = files[prefix + "creation-storage-cases.json"]
    wanted = files[prefix + "creation-storage-expected.json"]
    assert binding(cases) == native["inputs"] and binding(wanted) == native["expected"]
    expected = json.loads(wanted)
    assert {row["path"] for row in json.loads(cases)} == expected.keys()
    candidate = files[prefix + "candidate-creation-storage.jsonl"]
    assert candidate == files[prefix + "release-creation-storage.jsonl"]
    assert set(native["arms"]) == {"release", "candidate"}
    for arm in native["arms"].values():
        assert arm["run"]["exit"] == 0 and arm["run"]["log"] == arm["observation"] == binding(candidate)
    records = [json.loads(row) for row in candidate.splitlines()]
    assert len(records) == native["cases"] == len(expected) == 7
    assert {row["path"] for row in records} == expected.keys()
    products = {}
    for row in records:
        check = expected[row["path"]]
        if check["errors"]:
            assert json.loads(row["refusal"]) == {"ok": False, "errors": check["errors"], "evaluation_order": [], "items": {}}
        else:
            [action] = row["actions"]
            assert len(action["creates"]) == 1 and not action["removes"]
            products[row["path"]] = action["creates"][0]
    for name, product in products.items():
        if peer := expected[name]["same_as"]:
            assert product == products[peer]
    assert len(products) == 3
    assert native["diagnostics"] == sum(len(case["errors"]) for case in expected.values()) == 6
    return {"roots": len(axioms), "axioms": len(declared), "closure_declarations": closure,
            "negative_controls": 1 + len(controls), "formatter_mutations_detected_by_byte_check": 2,
            "native_cases": native["cases"], "diagnostics": native["diagnostics"]}


if __name__ == "__main__":
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent))
