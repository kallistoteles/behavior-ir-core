"""Verify the ordered representation Safety entry and native outcomes."""

import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile

ROOT = Path(__file__).resolve().parent
TREE = "f991097c41674442399c5141b2b660d536ddb47b"
COMMIT = "99f2e724b1f12222a1bbc53a0d779a8625e4dcf5"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}



def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def read_archive():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.representation-safety682.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage682.tar.xz.part{position:02d}"
        piece = (ROOT / row["name"]).read_bytes()
        assert 0 < len(piece) <= 90000 and binding(piece) == row["binding"]
        parts.append(piece)
    archive = b"".join(parts)
    assert binding(archive) == index["archive"] and len(archive) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as tar:
        for member in tar:
            path = PurePosixPath(member.name)
            assert not path.is_absolute() and ".." not in path.parts and not DENIED.intersection(path.parts)
            assert member.isfile() and member.name not in files and member.size <= 24 * 1024**2
            data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
            files[member.name] = data
    assert files.keys() == index["files"].keys()
    return files


ORIGINAL = "658ba73ee9baf1c8db787042f1f94d965dccd2c9"
TRIAL = "158c995bd9e3cc06a19cb88d99e3bd9e57f3bd1a"
PACKAGE = "DirectRepresentationSafetyMatch682"
MODULE_SOURCE = "crates/behavior-core/src/semantic/module.rs"
BOUNDS = "crates/behavior-core/src/admit/bounds.rs"
EXPR = "crates/behavior-core/src/semantic/expr.rs"


def verify_capture(files, load, role, name, tree):
    root = f"capture/{role}/"
    subject = load(root + "subject.json")
    scope = load(root + "scope-with-format.json")
    result = load(root + "result-with-format.json")
    acquisition = load(root + name + "-receipt.json")
    llbc = files[root + name + ".llbc"]
    assert subject == scope["trial"] == result["trial"] and subject["tree"] == tree
    assert result["exit"] == acquisition["exit"] == 0 and acquisition["input_tree"] == tree
    assert acquisition["intermediate"] == result["ir"] == binding(llbc)
    ir = json.loads(llbc)
    options = ir["translated"]["options"]
    assert options["start_from"] == scope["start_from"] == ["crate::admit::bounds::representation_safety"]
    assert options["opaque"] == scope["opaque"]
    assert not ir["has_errors"] and not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for label in (name, "Direct" + name):
        receipt = load(root + label + "-receipt.json")
        assert receipt["exit"] == 0 and receipt["stop"] is None
        for stream in ("stdout", "stderr"):
            assert receipt[stream] == binding(files[f"{root}{label}.{stream}"])
    for filename, digest in result["products"].items():
        assert binding(files[root + "generated/" + filename]) == digest
    for path, digest in scope["exact_sources"].items():
        source = files[f"source/{role}/{path}"]
        assert digest == {"blob": blob(source), "binding": binding(source)}
    for path in (BOUNDS, EXPR, MODULE_SOURCE):
        [entry] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                   and row["name"].get("Local") == path]
        assert entry["contents"].encode() == files[f"source/{role}/{path}"]
    if role == "match":
        source = files[f"source/{role}/{MODULE_SOURCE}"]
        assert load("scripts/module-source.json") == {
            "tree": tree, "blob": blob(source), "path": MODULE_SOURCE, "binding": binding(source)
        }
    return subject


def verify_proofs(files, load):
    mount = load("proof/mount.json")
    assert mount["additional_import"] == "LoopMonotonicity"
    for name, record in mount["modules"].items():
        filename = name + ("_Template" if name.endswith("External") else "") + ".lean"
        origin = files[f"capture/match/generated/{filename}"]
        actual = files[f"proof/project/{PACKAGE}/{name}.lean"]
        assert record["raw"] == binding(origin) and record["mounted"] == binding(actual)
        if name == "Funs":
            before = b"public import Aeneas\n"
            assert origin.count(before) == 1
            assert actual == origin.replace(before, before + b"public import LoopMonotonicity\n")
    for name, record in load("proof/safety-rebound.json").items():
        previous = files[f"proof/original/{name}.lean"]
        actual = files[f"proof/project/{name}.lean"]
        assert record["prior"] == binding(previous) and record["current"] == binding(actual)
        assert previous.replace(b"DirectVerificationChildrenJoined681", PACKAGE.encode()) == actual

    def parent_body(contents):
        return contents.split(b"\ndef admit.bounds.complete_facts\n", 1)[1].split(b"\npartial_fixpoint", 1)[0]

    old = parent_body(files["previous/Funs.lean"])
    current = parent_body(files["capture/match/generated/Funs.lean"])
    assert old.split() == current.split()
    start = "  let ek ← semantic.expr.Expr.impl.kind e\n".encode()
    suffix = start + current.split(start, 1)[1]
    rebound = files["proof/project/ParentTransfer.lean"]
    assert rebound.split(start, 1)[1].split(b"\ntheorem exactSplit", 1)[0].strip() == suffix.split(start, 1)[1].strip()

    per_root = load("proof/safety-entry-proof-axioms.json")
    closure = set(load("proof/safety-entry-kernel-axioms.json")["closure"])
    roots = set(re.findall(r"^#check (\S+)$", files["proof/project/SafetyEntryChecks.lean"].decode(), re.M))
    expected = {
        "ParentTransfer.exactOrderedTransfer", "InheritedDiagnostic.parentPreservesChildError",
        "InheritedDiagnostic.completePreservesReportedChildError", "CompleteDiagnostic.completeKeepsInitialDiagnostic",
        "SafetyEntry.exactDerivedLoop", "SafetyEntry.exactOrderedRegistry", "SafetyEntry.exactEntry",
        "SafetyEntry.exactOrderedEntry", "SafetyEntry.reportsChildDiagnostic", "SafetyEntry.acceptsExactlyWhenNoDiagnostic",
    }
    assert roots == expected == set(per_root)
    assert set().union(*(set(values) for values in per_root.values())) <= closure
    assert not ({"sorryAx", "behavior_core.admit.bounds.complete_facts",
                 "behavior_core.admit.bounds.representation_safety"} & closure)
    for label, code, marker in (
        ("safety-entry-fresh-kernel", 0, b"Fresh default kernel accepted 10 roots"),
        ("safety-entry-wrong-proof", 1, b"declaration type mismatch, 'SafetyEntry.exactOrderedEntry'"),
        ("safety-entry-changed-verdict", 1, b"is not definitionally equal"),
    ):
        base = f"proof/logs/{label}"
        log = files[base + ".log"]
        receipt = load(base + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    proof = files["proof/project/SafetyEntry.lean"]
    original = b"  | none => .Ok ()\n  | some error => .Err error"
    assert proof.count(original) == 1
    assert files["proof/project/ChangedSafetyVerdict.lean"] == proof.replace(
        original, b'  | none => .Err "missing diagnostic"\n  | some _ => .Ok ()'
    )


def verify_native(files, load, subjects):
    different = set()
    for role, subject in subjects.items():
        root = f"native/{role}/"
        proof = load(root + "result.json")
        assert proof["subject"] == subject and proof["build"]["exit"] == proof["link"]["exit"] == proof["run"]["exit"] == 0
        assert proof["build"]["log"] == binding(files[root + "locked-release-build.log"])
        assert proof["inputs"] == binding(files[root + "fixtures.json"])
        observed = files[root + "observed.jsonl"]
        assert proof["run"]["log"] == binding(observed)
        rows = list(map(json.loads, observed.splitlines()))
        assert len(rows) == proof["observations"] == 14
        cases = {"dependent", "reverse_declarations"}
        invalid = {"unbounded_sum", "invalid_dependency", "comparison_with_invalid_child"}
        intended_reads = invalid | {"literal", "finite_sum", "minimum_ratio", "valid_dependency"}
        assert {(row["case"], row["read"]) for row in rows} == {(case, read) for case in cases for read in intended_reads}
        for row in rows:
            assert row["diagnostic"] == ("exact_representation_not_justified" if row["read"] in invalid else None)
            assert set(row["order"]) == {"y_int", "b_uses_int", "z_sum", "a_uses_sum"}
            assert row["order"].index("z_sum") < row["order"].index("a_uses_sum")
            assert row["order"].index("y_int") < row["order"].index("b_uses_int")
            assert len(row["derived"]) == 4
        different.add(proof["library"]["sha256"])
    assert len(different) == 2
    for item in ("fixtures.json", "observed.jsonl"):
        assert files["native/original/" + item] == files["native/match/" + item]
    tests = load("native/verification/result.json")
    log = files["native/verification/representation-suites.log"]
    assert tests["subject"] == subjects["match"] and tests["run"]["exit"] == 0 and tests["run"]["log"] == binding(log)
    assert tests["suites"] == ["soundness_regressions", "closure", "command_safety"]
    counts = re.findall(rb"^test result: ok\. (\d+) passed; 0 failed; 0 ignored;", log, re.M)
    assert len(counts) == 3 and sum(map(int, counts)) == tests["passed"] == 24


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    original = verify_capture(files, load, "original", "RepresentationSafety682", ORIGINAL)
    match = verify_capture(files, load, "match", "RepresentationSafetyMatch682", TRIAL)
    assert original == load("source/baseline.json") and match["baseline_tree"] == original["tree"]
    assert match["baseline_commit"] == original["commit"]
    assert b"CoreOpsFunctionFnOnceTupleEResult.call_once" in files["previous/Funs-caller-mount.log"]
    previous_source = files["source/original/" + BOUNDS]
    assert previous_source.count(b"    error.map_or(Ok(()), Err)\n") == 1
    assert files["source/match/" + BOUNDS] == previous_source.replace(
        b"    error.map_or(Ok(()), Err)\n",
        b"    match error {\n        Some(message) => Err(message),\n        None => Ok(()),\n    }\n"
    )
    verify_proofs(files, load)
    verify_native(files, load, {"original": original, "match": match})
    print("Verified 10 fresh representation Safety roots, 14 exact native outcomes and 24 verification tests.")
