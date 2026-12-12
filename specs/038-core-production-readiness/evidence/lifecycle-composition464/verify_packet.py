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
    assert index["format"] == "core038.lifecycle-composition464.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage464.tar.xz.part{number:02}"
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
    prefix = "stage464/"
    links = json.loads(files["source-binding.json"])
    assert links["actual_source_tree"] == "7b0c0c9079ecf6834dd0a349db79a69521990873"
    assert binding(files["refinement/LifecycleFormatted.lean"]) == links["stage463_members"]["stage463/project/LifecycleFormatted.lean"]

    def receipt(name, code, source=None):
        log = files[f"{prefix}logs/{name}.log"]
        actual = json.loads(files[f"{prefix}logs/{name}.json"])
        assert actual["exit"] == code and actual["log"] == binding(log)
        if source:
            assert actual["source"] == binding(files[f"{prefix}project/{source}.lean"])
        return log.decode()

    modules = ("RetainedFieldStep", "RetainedFieldFold", "RetainedAcceptedIdentity", "RetainedAcceptedCreation",
               "RetainedAcceptedRemoval", "RetainedCreationCompleteness", "RetainedLifecycleFold",
               "RetainedFieldAdmission", "RetainedIdentityRefusal", "RetainedCreationRefusal",
               "RetainedFieldMeaning", "RetainedFieldAgreement", "RetainedEntryObservation",
               "RetainedRemovalOutcome", "RetainedCreateOutcome", "RetainedLifecycleDispatch")
    for name in modules:
        receipt(name, 0, name)
    audit = receipt("LifecycleCompositionProofs", 0, "LifecycleCompositionProofs")
    axioms = re.findall(r"'([^']+)' (?:depends on axioms: \[(.*?)\]|does not depend on any axioms)", audit, re.S)
    roots = [name for name, _ in axioms]
    source = files[f"{prefix}project/LifecycleCompositionProofs.lean"].decode()
    assert roots == re.findall(r"^#print axioms (\S+)$", source, re.M)
    assert len(roots) == 23 and roots[-1] == "RetainedLifecycleDispatch.exactComposedLifecycle"
    declared = {name.strip() for _, axes in axioms for name in axes.split(",") if name.strip()}
    assert "sorryAx" not in declared
    replay = receipt("lifecycle-composition-fresh-kernel", 0)
    leaves = set(re.findall(r"^Declared axiom in closure (\S+)$", replay, re.M))
    assert leaves == declared and "Fresh default kernel accepted 23 roots" in replay
    closure = int(re.search(r"Selected closure contained (\d+) declarations", replay).group(1))
    substitution = receipt("lifecycle-composition-substituted-proof", 1)
    assert "(kernel) declaration type mismatch" in substitution
    controls = ("WrongFieldAppendOrder", "WrongEffectIdentity", "WrongLifecycleRefusal", "WrongUnknownEntity")
    for label in controls:
        failure = receipt(label, 1, label).lower()
        assert any(token in failure for token in ("type mismatch", "unsolved goals", "rewrite failed", "`rfl` failed"))

    native = json.loads(files[prefix + "lifecycle-composition-result.json"])
    before = json.loads(files[prefix + "error-buffer-result.json"])
    cases = files[prefix + "lifecycle-composition-cases.json"]
    wanted = files[prefix + "lifecycle-composition-expected.json"]
    expected = json.loads(wanted)
    assert binding(cases) == native["inputs"] and binding(wanted) == native["expected"]
    assert native["candidate_tree"] == before["candidate_tree"] == links["actual_source_tree"]
    assert native["reference_tree"] == before["reference_tree"] == "6380aa7156439f62404ac45faeab2ddeb52e4929"
    archived = files[prefix + "candidate-lifecycle-composition.jsonl"]
    assert archived == files[prefix + "release-lifecycle-composition.jsonl"]
    assert native["arms"]["release"]["binary"] != native["arms"]["candidate"]["binary"]
    for name, arm in native["arms"].items():
        assert arm["binary"] == before["arms"][name]["binary"]
        assert arm["run"]["exit"] == 0 and arm["observation"] == arm["run"]["log"] == binding(archived)
    results = [json.loads(row) for row in archived.splitlines()]
    assert len(results) == native["cases"] == len(expected) == 4
    assert {row["path"] for row in results} == expected.keys() == {row["path"] for row in json.loads(cases)}
    accepted = {}
    for result in results:
        name = result["path"]
        errors = expected[name]["errors"]
        if errors:
            assert json.loads(result["refusal"]) == {"ok": False, "errors": errors, "evaluation_order": [], "items": {}}
        else:
            [accepted[name]] = result["actions"]
    base = accepted["grouped"]
    assert len(base["creates"]) == len(base["removes"]) == 2
    assert base["creates"][0]["hash"] != base["creates"][1]["hash"]
    for name, observed in accepted.items():
        assert observed["creates"] == [base["creates"][index] for index in expected[name]["creation_order"]]
        assert [row["parameter"] for row in observed["removes"]] == expected[name]["removal_order"]
        assert {row["parameter"]: row for row in observed["removes"]} == {row["parameter"]: row for row in base["removes"]}
    assert native["diagnostics"] == sum(len(case["errors"]) for case in expected.values()) == 6
    return {"roots": len(roots), "axioms": len(declared), "closure_declarations": closure,
            "negative_controls": len(controls) + 1, "native_cases": len(results), "diagnostics": native["diagnostics"]}


if __name__ == "__main__":
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent))
