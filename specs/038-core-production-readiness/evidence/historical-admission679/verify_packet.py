"""Verify the historical numeric proof and exact native outputs."""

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
    assert index["format"] == "core038.historical-admission679.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage679.tar.xz.part{position:02d}"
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


TRIAL = "68ca2d96263b2ff195e5b96e2abd99f6a90c7ec1"
BOUNDS = "crates/behavior-core/src/admit/bounds.rs"
TYPECHECK = "crates/behavior-core/src/admit/typecheck.rs"
PACKAGE = "DirectHistoricalFold679"


def verify_capture(files, load, label, name, tree, code):
    root = f"capture/{label}/"
    chosen = "Direct" + name
    trial = load(root + "subject.json")
    scope = load(root + "scope-with-format.json")
    result = load(root + "result-with-format.json")
    acquisition = load(root + name + "-receipt.json")
    ir_bytes = files[root + name + ".llbc"]
    assert scope["trial"] == result["trial"] == trial and trial["tree"] == tree
    assert result["exit"] == code and acquisition["input_tree"] == tree
    assert acquisition["exit"] == 0 and acquisition["intermediate"] == result["ir"] == binding(ir_bytes)
    for selected, status in ((name, 0), (chosen, code)):
        receipt = load(root + selected + "-receipt.json")
        assert receipt["exit"] == status and receipt["stop"] is None
        for stream in ("stdout", "stderr"):
            assert receipt[stream] == binding(files[root + selected + "." + stream])
    ir = json.loads(ir_bytes)
    options = ir["translated"]["options"]
    assert options["start_from"] == scope["start_from"] and options["opaque"] == scope["opaque"]
    assert not ir["has_errors"] and not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    source_tree = "qualified" if tree == TREE else "trial"
    for path, digest in scope["exact_sources"].items():
        source = files[f"source/{source_tree}/{path}"]
        assert digest == {"blob": blob(source), "binding": binding(source)}
        if path == BOUNDS or (label == "caller" and path == TYPECHECK):
            [entry] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                       and row["name"].get("Local") == path]
            assert entry["contents"].encode() == source
    for name, digest in result["products"].items():
        assert binding(files[root + "generated/" + name]) == digest
    if code:
        diagnostic = files[root + chosen + ".stdout"]
        assert b"Mixed declaration groups" in diagnostic and b"complete_facts" in diagnostic
    return trial


def verify_proofs(files, load):
    mount = load("proof/proved-loop-mount.json")
    assert mount["additional_import"] == "LoopMonotonicity"
    for name, record in mount["modules"].items():
        upstream = name + ("_Template" if name.endswith("External") else "") + ".lean"
        recorded = files[f"capture/historical/generated/{upstream}"]
        assert record["raw"] == binding(recorded)
        actual = files[f"proof/project/{PACKAGE}/{name}.lean"]
        assert record["mounted"] == binding(actual)
        if name == "Funs":
            before = b"public import Aeneas\n"
            assert recorded.count(before) == 1
            assert actual == recorded.replace(before, before + b"public import LoopMonotonicity\n")
        caller = files[f"capture/caller/generated/{upstream}"].replace(b"DirectHistoricalAdmission680",
                                                                       PACKAGE.encode())
        if name == "Funs":
            marker = b"/-- [behavior_core::admit::typecheck::record_representation_facts]:"
            prefix, owner = caller.split(marker)
            assert recorded == prefix + b"end behavior_core\n"
            added = files["proof/project/HistoricalAdmissionOwner.lean"]
            assert added.endswith(marker + owner)
            assert load("proof/admission-mount.json")["source"] == binding(added)
        else:
            assert caller == recorded
    original = load("proof/mount.json")
    assert original["replacements"] == mount["replacements"]
    assert original["replacements"] == {"alloc.collections.btree.map.BTreeMap": 1}
    for name, record in original["modules"].items():
        assert mount["modules"][name]["raw"] == record["raw"]
        if name != "Funs":
            assert mount["modules"][name]["mounted"] == record["mounted"]

    per_root = load("proof/historical-proof-axioms.json")
    closure = set(load("proof/historical-kernel-axioms.json")["closure"])
    roots = set(re.findall(r"^#check (\S+)$", files["proof/project/HistoricalBoundsChecks.lean"].decode(), re.M))
    expected = {
        "monotone_loop_body", "HistoricalBounds.historicalFactsKeepsDiagnostic",
        "HistoricalBounds.factsKeepsDiagnostic", "HistoricalBounds.comparisonKeepsFirstDiagnostic",
        "HistoricalBounds.foldKeepsQueryDiagnostic", "HistoricalSum.exactSum",
        "HistoricalSum.coefficientWithinWord", "HistoricalSum.exactDiagnosticOrder",
        "HistoricalAdmission.withoutDiagnostic", "HistoricalAdmission.appendsOneDiagnostic",
    }
    assert roots == expected == set(per_root)
    assert set().union(*(set(values) for values in per_root.values())) <= closure
    forbidden = {"sorryAx", "behavior_core.admit.bounds.historical_facts",
                 "behavior_core.admit.bounds.historical_sum", "behavior_core.admit.bounds.arithmetic_bound_error",
                 "behavior_core.admit.typecheck.record_representation_facts"}
    assert not (forbidden & closure)
    for label, code, marker in (
        ("admission-numeric-fresh-kernel", 0, b"Fresh default kernel accepted 10 roots"),
        ("admission-numeric-wrong-proof", 1, b"declaration type mismatch, 'HistoricalBounds.historicalFactsKeepsDiagnostic'"),
    ):
        base = f"proof/logs/{label}"
        log = files[base + ".log"]
        receipt = load(base + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log


def verify_native(files, load, subject):
    actual = load("native/result.json")
    previous = load("native/frozen/result.json")
    assert actual["subject"] == subject and previous["subject"]["tree"] == TREE
    assert actual["build"]["exit"] == actual["link"]["exit"] == 0
    assert actual["build"]["log"] == binding(files["native/locked-release-build.log"])
    assert b'"reason":"build-finished","success":true' in files["native/locked-release-build.log"]
    for name, output, count, field in (
        ("prior", "prior-frozen.jsonl", 49, "result"),
        ("combined", "combined.jsonl", 6, "output"),
    ):
        row = actual["matrices"][name]
        assert row["inputs"] == previous[name]["cases"] == binding(files[f"native/frozen/{name}.json"])
        observed = files[f"native/{name}.jsonl"]
        assert row["cases"] == len(observed.splitlines()) == count
        assert row["run"]["exit"] == 0
        assert binding(observed) == row["run"]["log"] == previous[name][field]
        assert observed == files[f"native/frozen/{output}"]


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    subject = verify_capture(files, load, "historical", "HistoricalFold679", TRIAL, 0)
    assert verify_capture(files, load, "caller", "HistoricalAdmission680", TRIAL, 0) == subject
    baseline = verify_capture(files, load, "verification", "CompleteBounds680", TREE, 2)
    assert baseline == load("source/baseline.json") and baseline["commit"] == COMMIT
    assert (subject["baseline_tree"], subject["baseline_commit"]) == (TREE, COMMIT)
    assert re.findall(rb"^diff --git a/(.+?) b/(.+?)$", files["source/source.patch"], re.M) == [
        (BOUNDS.encode(), BOUNDS.encode())
    ]
    verify_proofs(files, load)
    verify_native(files, load, subject)
    print("Verified 10 fresh historical numeric and admission roots and 55 exact native outputs.")
