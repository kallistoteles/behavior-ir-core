"""Verify the ordered verification child traversal and scoped native suites."""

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
    assert index["format"] == "core038.verification-child680.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage680.tar.xz.part{position:02d}"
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


TRIAL = "efe2bfcd169ecfbd61d65ebecdc11b186ab39a23"
OWNER = "crates/behavior-core/src/admit/bounds.rs"
RAW = "CompleteBoundsLoop680"
PACKAGE = "Direct" + RAW


def verify_capture(files, load):
    subject = load("capture/subject.json")
    scope = load("capture/scope-with-format.json")
    result = load("capture/result-with-format.json")
    acquisition = load(f"capture/{RAW}-receipt.json")
    ir_bytes = files[f"capture/{RAW}.llbc"]
    assert subject == scope["trial"] == result["trial"]
    assert (subject["baseline_tree"], subject["baseline_commit"], subject["tree"]) == (TREE, COMMIT, TRIAL)
    assert result["exit"] == acquisition["exit"] == 0 and acquisition["input_tree"] == TRIAL
    assert acquisition["intermediate"] == result["ir"] == binding(ir_bytes)
    roots = ["crate::admit::bounds::complete_facts", "crate::admit::bounds::verification_leaf"]
    ir = json.loads(ir_bytes)
    options = ir["translated"]["options"]
    assert options["start_from"] == scope["start_from"] == roots and options["opaque"] == scope["opaque"]
    assert not ir["has_errors"] and not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for label in (RAW, PACKAGE):
        receipt = load(f"capture/{label}-receipt.json")
        assert receipt["exit"] == 0 and receipt["stop"] is None
        for stream in ("stdout", "stderr"):
            assert receipt[stream] == binding(files[f"capture/{label}.{stream}"])
    for name, digest in result["products"].items():
        assert binding(files["generated/" + name]) == digest
    for path, digest in scope["exact_sources"].items():
        source = files[f"source/{path}"]
        assert digest == {"blob": blob(source), "binding": binding(source)}
        if path == OWNER:
            [entry] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                       and row["name"].get("Local") == path]
            assert entry["contents"].encode() == source
    assert re.findall(rb"^diff --git a/(.+?) b/(.+?)$", files["source/source.patch"], re.M) == [
        (OWNER.encode(), OWNER.encode())
    ]
    return subject


def verify_proofs(files, load):
    mount = load("proof/mount.json")
    for name, record in mount["modules"].items():
        filename = name + ("_Template" if name.endswith("External") else "") + ".lean"
        origin = files[f"generated/{filename}"]
        assert record["raw"] == binding(origin)
        actual = files[f"proof/project/{PACKAGE}/{name}.lean"]
        if name == "Funs":
            before = b"public import Aeneas\n"
            assert origin.count(before) == 1
            assert actual == origin.replace(before, before + b"public import LoopMonotonicity\n")
            receipt = load("proof/logs/verified-complete-bound-loop.json")
            assert receipt["exit"] == 0 and receipt["source"] == binding(actual)
        else:
            assert record["mounted"] == binding(actual)
    per_root = load("proof/verification-proof-axioms.json")
    closure = set(load("proof/verification-kernel-axioms.json")["closure"])
    expected = {"monotone_loop_body", "VerificationBoundsTraversal.exactChildTraversal"}
    roots = set(re.findall(r"^#check (\S+)$", files["proof/project/VerificationBoundsChecks.lean"].decode(), re.M))
    assert roots == expected == set(per_root)
    assert set().union(*(set(values) for values in per_root.values())) <= closure
    assert not ({"sorryAx", "behavior_core.admit.bounds.complete_facts", "behavior_core.admit.bounds.complete_facts_loop"}
                & closure)
    for label, code, marker in (
        ("verification-child-fresh-kernel", 0, b"Fresh default kernel accepted 2 roots"),
        ("verification-child-wrong-proof", 1, b"declaration type mismatch, 'VerificationBoundsTraversal.exactChildTraversal'"),
    ):
        base = f"proof/logs/{label}"
        log = files[base + ".log"]
        receipt = load(base + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log


def verify_native(files, load, subject):
    actual = load("native/result.json")
    assert actual["subject"] == subject and actual["run"]["exit"] == 0
    assert actual["suites"] == ["soundness_regressions", "closure", "command_safety"]
    assert all(option in actual["run"]["argv"] for option in ("--release", "--offline", "--locked"))
    log = files["native/representation-suites.log"]
    assert actual["run"]["log"] == binding(log)
    totals = re.findall(rb"^test result: ok\. (\d+) passed; 0 failed; 0 ignored;", log, re.M)
    assert len(totals) == 3 and sum(map(int, totals)) == actual["passed"] == 24


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    subject = verify_capture(files, load)
    verify_proofs(files, load)
    verify_native(files, load, subject)
    print("Verified 2 fresh ordered traversal roots and 24 existing native tests.")
