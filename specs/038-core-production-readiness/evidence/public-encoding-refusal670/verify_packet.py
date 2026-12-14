"""Verify the exact source proof and the small native error-routing controls."""

import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile

ROOT = Path(__file__).resolve().parent
TREE = "f991097c41674442399c5141b2b660d536ddb47b"
PACKAGE = "DirectAssemblyWithModuleIdentities668"
ROLES = {
    "CheckedIdentityRefusal.refusesEntry", "CheckedIdentityRefusal.refusesRows",
    "CheckedIdentityRefusal.fixedHeader", "CheckedIdentityRefusal.refusesMapCount",
    "CheckedIdentityRefusal.refusesMapName", "CheckedIdentityRefusal.refusesMap",
    "AdmissionEncodingRefusal.exactLimit", "AdmissionEncodingRefusal.exactDiagnostic",
    "AdmissionEncodingRefusal.exactReport", "AdmissionEncodingRefusal.exactRejectedBuild",
    "AdmissionEncodingRefusal.exactPublicEncodingRefusal",
}
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def read_archive():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.public-encoding-refusal670.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage670.tar.xz.part{position:02d}"
        piece = (ROOT / row["name"]).read_bytes()
        assert 0 < len(piece) <= 90000 and binding(piece) == row["binding"]
        parts.append(piece)
    archive = b"".join(parts)
    assert binding(archive) == index["archive"]
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as tar:
        for member in tar:
            path = PurePosixPath(member.name)
            assert not path.is_absolute() and ".." not in path.parts and not DENIED.intersection(path.parts)
            assert member.isfile() and member.name not in files and member.size <= 16 * 1024**2
            data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
            files[member.name] = data
    assert files.keys() == index["files"].keys()
    return files


def verify_proofs(files):
    load = lambda path: json.loads(files[path])
    subject = load("combined/subject.json")
    assert subject["tree"] == TREE
    scope = load("combined/scope-with-format.json")
    result = load("combined/result-with-format.json")
    assert scope["trial"] == result["trial"] == subject and result["exit"] == 0
    assert "crate::admit::hash::module_v2" in scope["start_from"]
    assert "crate::admit::hash::module_v2" not in scope["opaque"]
    for path in ("crates/behavior-core/src/admit/hash.rs", "crates/behavior-core/src/admit/mod.rs",
                 "crates/behavior-core/src/admit/typecheck.rs", "crates/behavior-core/src/commands.rs",
                 "crates/behavior-core/src/wire.rs"):
        original = files["qualified/" + path]
        assert scope["exact_sources"][path] == {"blob": blob(original), "binding": binding(original)}
    previous = load("previous/669-readback.json")
    assert previous["commit"] == "ed9ff29a47523ae20de12373c603f1c99054f530"
    assert load("previous/669-archive-index.json")["format"] == "core038.combined-module-identity669.v1"
    allowed = {"Classical.choice", "Quot.sound", "propext"}
    for module in ("TypesExternal", "FunsExternal"):
        file = files[f"combined/lean/project/{PACKAGE}/{module}.lean"]
        receipt = load(f"combined/lean/logs/combined-mount-{module}.json")
        assert receipt["source"] == binding(file) and receipt["exit"] == 0
        allowed.update(re.findall(rb"^axiom\s+([\w.]+)", file, re.M)[index].decode()
                       for index in range(len(re.findall(rb"^axiom\s+([\w.]+)", file, re.M))))
    closure = set(load("proof/refusal-kernel-axioms.json")["closure"])
    roles = load("proof/refusal-proof-axioms.json")
    assert set(roles) == ROLES and set().union(*(set(row) for row in roles.values())) <= closure <= allowed
    assert "sorryAx" not in closure
    for label, module in (
        ("checked-refusal-final", "CheckedIdentityRefusal"),
        ("public-encoding-refusal-final", "AdmissionEncodingRefusal"),
        ("AdmissionEncodingChecks", "AdmissionEncodingChecks"),
    ):
        receipt = load(f"proof/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["product"]["bytes"] > 0
        assert receipt["source"] == binding(files[f"proof/project/{module}.lean"])
        assert receipt["log"] == binding(files[f"proof/logs/{label}.log"])
    for label, code, marker in (
        ("admission-encoding-kernel", 0, f"Fresh default kernel accepted {len(ROLES)} roots"),
        ("admission-encoding-wrong-proof", 1, "declaration type mismatch, 'AdmissionEncodingRefusal.exactPublicEncodingRefusal'"),
    ):
        receipt = load(f"proof/logs/{label}.json")
        raw = files[f"proof/logs/{label}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(raw) and marker.encode() in raw
    return subject


def verify_native(files, subject):
    load = lambda path: json.loads(files[path])
    record = load("native/result.json")
    assert record["subject"] == load("native/subject.json") == subject
    assert record["fault_tree"] != TREE
    actual = files["qualified/crates/behavior-core/src/admit/hash.rs"].decode()
    mutant = files["native/source/crates/behavior-core/src/admit/hash.rs"].decode()
    original_count = "    e.count(entries.len())?;"
    original_text = "        e.str(n)?;"
    before = actual.index("pub(crate) fn module_v2(")
    after = actual.index("\n/// What a projection", before)
    trial = mutant[before:mutant.index("\n/// What a projection", before)]
    count_guard = """    if entries.keys().any(|(_, name)| name == "CountLimitReceipt") {
        e.count(usize::try_from(u64::from(u32::MAX) + 1).unwrap())?;
    }
"""
    name_guard = """        if n == "NameLimitReceipt" {
            e.count(usize::try_from(u64::from(u32::MAX) + 1).unwrap())?;
        }
"""
    assert trial.count(count_guard) == trial.count(name_guard) == 1
    assert trial.replace(count_guard, "").replace(name_guard, "") == actual[before:after]
    assert mutant == actual[:before] + trial + actual[after:]
    assert trial.index(count_guard) < trial.index(original_count) < trial.index(name_guard) < trial.index(original_text)
    assert record["compiled"]["exit"] == 0 and record["compiled"]["log"] == binding(files["native/fault-build.log"])
    assert record["compiled"]["reused_after_fixture_correction"] is True
    assert record["cases"] == binding(files["native/retried-observations/cases.json"])
    assert record["observed"]["original"]["library"] != record["observed"]["fault"]["library"]
    assert record["observed"]["original"]["executable"] != record["observed"]["fault"]["executable"]
    cases = load("native/retried-observations/cases.json")
    assert [row["path"] for row in cases] == ["unaffected", "count-limit", "name-limit", "earlier-refusal", "legacy"]
    raw_command_error = files["qualified/crates/behavior-core/src/commands.rs"].decode()
    code, message = re.search(r'fn encoding_limit\(\) -> CommandError \{\s*CommandError \{\s*code: "([^"]+)",\s*message: "([^"]+)"', raw_command_error).groups()
    expected = {"ok": False, "errors": [{"code": code, "message": message}], "evaluation_order": [], "items": {}}
    assert code == "ENCODING_LIMIT" and record["expected_limit"] == expected
    observations = []
    for kind in ("original", "fault"):
        run = record["observed"][kind]["run"]
        raw = files[f"native/retried-observations/{kind}.jsonl"]
        assert run["exit"] == 0 and run["log"] == binding(raw)
        observations.append([json.loads(line) for line in raw.splitlines()])
    for original, fault, fixture in zip(*observations, cases, strict=True):
        label = fixture["path"]
        assert original["path"] == fault["path"] == label
        assert original["text_admission"] == original["wire_admission"]
        assert fault["text_admission"] == fault["wire_admission"]
        report = json.loads(original["text_admission"]["report"])
        if label in ("count-limit", "name-limit"):
            assert report["ok"] and fault["text_admission"]["module_debug"] is None
            assert json.loads(fault["text_admission"]["report"]) == expected
        else:
            assert original == fault
            assert report["ok"] == (label != "earlier-refusal")
    [initial_legacy] = [row for line in files["native/original.jsonl"].splitlines() if (row := json.loads(line))["path"] == "legacy"]
    assert json.loads(initial_legacy["text_admission"]["report"])["errors"][0]["code"] == "ARITY_MISMATCH"


if __name__ == "__main__":
    files = read_archive()
    verified = verify_proofs(files)
    verify_native(files, verified)
    print("Verified eleven fresh Lean roots and both real native encoding-error routes on the bounded control.")
