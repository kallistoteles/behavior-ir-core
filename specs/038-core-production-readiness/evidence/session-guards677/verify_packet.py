"""Verify the exact Session guard proofs and native comparison evidence."""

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
    assert index["format"] == "core038.session-guards677.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage677.tar.xz.part{position:02d}"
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


TRIAL = "f6fef8a46fe2b8701287c0b72c1cd58bb028d6f9"
OWNER = "crates/behavior-store/src/store/session.rs"
DOCUMENTS = "crates/behavior-store/src/documents.rs"
PACKAGE = "DirectSessionGuards677"


def verify_capture(files, load):
    baseline = load("original/capture/subject.json")
    trial = load("guards/capture/subject.json")
    assert baseline == load("guards/capture/baseline.json")
    assert (baseline["tree"], baseline["commit"]) == (TREE, COMMIT)
    assert (trial["baseline_tree"], trial["baseline_commit"], trial["tree"]) == (TREE, COMMIT, TRIAL)
    assert re.findall(rb"^diff --git a/(.+?) b/(.+?)$", files["guards/capture/source.patch"], re.M) == [
        (OWNER.encode(), OWNER.encode())]
    assert files[f"original/source/{DOCUMENTS}"] == files[f"guards/source/{DOCUMENTS}"]
    for role, subject, name, exit_code, marker in (
        ("original", baseline, "SessionAcceptance677", 2, b"InterpBorrowsCore.ml"),
        ("guards", trial, "SessionGuards677", 0, b"Generated: /output/Funs.lean"),
        ("joined", trial, "SessionGuardsJoined677", 2, b"InterpBorrows.ml"),
    ):
        base = f"{role}/capture/"
        scope_name, result_name = ("scope-joined.json", "result-joined.json") if role == "joined" else (
            "scope-with-format.json", "result-with-format.json")
        scope = load(base + scope_name)
        result = load(base + result_name)
        raw = files[base + name + ".llbc"]
        acquisition = load(base + name + "-receipt.json")
        assert scope["trial"] == result["trial"] == load(base + "subject.json") == subject
        assert acquisition["exit"] == 0 and acquisition["input_tree"] == subject["tree"]
        assert acquisition["intermediate"] == result["ir"] == binding(raw)
        assert result["exit"] == exit_code
        for label in (name, "Direct" + name):
            receipt = load(base + label + "-receipt.json")
            assert receipt["exit"] == (0 if label == name else exit_code) and receipt["stop"] is None
            for stream in ("stdout", "stderr"):
                assert receipt[stream] == binding(files[base + label + "." + stream])
        assert marker in files[base + "Direct" + name + ".stdout"]
        ir = json.loads(raw)
        options = ir["translated"]["options"]
        assert options["start_from"] == scope["start_from"] and options["opaque"] == scope["opaque"]
        assert not ir["has_errors"] and not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
        material = "guards" if role == "joined" else role
        for path, digest in scope["exact_sources"].items():
            source = files[f"{material}/source/{path}"]
            assert digest == {"blob": blob(source), "binding": binding(source)}
            if path in (OWNER, DOCUMENTS):
                [entry] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_store"
                           and row["name"].get("Local") == path]
                assert entry["contents"].encode() == source
        if exit_code == 0:
            for name, digest in result["products"].items():
                assert binding(files["guards/generated/" + name]) == digest
        else:
            assert not result["products"]
    return trial, baseline


def verify_proofs(files, load):
    mount = load("proof/mount.json")["modules"]
    assert set(mount) == {"Types", "FunsExternal", "Funs"}
    for name, recorded in mount.items():
        upstream = name + ("_Template" if name.endswith("External") else "") + ".lean"
        assert recorded["raw"] == binding(files[f"guards/generated/{upstream}"])
        assert recorded["mounted"] == binding(files[f"proof/project/{PACKAGE}/{name}.lean"])
    emitted = files[f"proof/project/{PACKAGE}/Funs.lean"]
    for name in (b"require_observed_head", b"history_matches", b"contract"):
        assert b"\ndef store.session." + name in emitted
    per_root = load("proof/session-proof-axioms.json")
    closure = set(load("proof/session-kernel-axioms.json")["closure"])
    roles = re.findall(rb"^#check (\S+)$", files["proof/project/SessionGuardChecks.lean"], re.M)
    assert len(roles) == 10 and {name.decode() for name in roles} == set(per_root)
    assert set().union(*(set(values) for values in per_root.values())) <= closure
    assert not any(name.split(".")[-1] in ("sorryAx", "require_observed_head", "history_matches") for name in closure)
    for label, code, marker in (
        ("session-guards-kernel", 0, b"Fresh default kernel accepted 10 roots"),
        ("session-guards-wrong-proof", 1, b"declaration type mismatch, 'ExactHistoryGuards.exactRequiredHead'"),
    ):
        location = f"proof/logs/{label}"
        log = files[location + ".log"]
        receipt = load(location + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log


def verify_native(files, load, trial, baseline):
    tests = load("native/suites/session-tests.json")
    log = files["native/suites/session-tests.log"]
    assert tests["subject"] == trial and tests["run"]["exit"] == 0 and tests["run"]["log"] == binding(log)
    assert tests["suites"] == ["session_protocol", "session_documents", "replay_evidence_authority"]
    passed = re.findall(rb"^test result: ok\. (\d+) passed; 0 failed; 0 ignored;", log, re.M)
    assert len(passed) == tests["observed_suites"] == 3 and sum(map(int, passed)) == tests["passed"] == 84
    expected_statuses = ("Ready", "Prepared", "Quarantined", "CommittedUndelivered", "ObservationUndelivered")
    coordinates = ("equal", "format", "store", "state", "position", "record", "backend-error")
    proof = load("native/matrix/result.json")
    assert proof["subject"] == trial and proof["baseline"] == baseline
    patch = files["native/matrix/observation.patch"]
    assert proof["probe"] == binding(patch) and not re.search(rb"^-(?!-- )", patch, re.M)
    additions = re.findall(rb"^\+(?!\+\+ )(.*)$", patch, re.M)
    assert b"\n".join(additions) + b"\n" == files["native/matrix/observe.rs"]
    log = files["native/matrix/native.log"]
    assert proof["run"]["exit"] == 0 and proof["run"]["log"] == binding(log)
    assert b"test result: ok. 1 passed; 0 failed" in log
    observed = files["native/matrix/observed.jsonl"]
    assert proof["observed"] == binding(observed)
    rows = list(map(json.loads, observed.splitlines()))
    emitted = [json.loads(row.split(b" ", 1)[1]) for row in log.splitlines() if row.startswith(b"GUARD_OBSERVATION ")]
    assert rows == emitted and len(rows) == proof["cases"] == 35
    assert [(row["initial"], row["coordinate"]) for row in rows] == [(s, c) for s in expected_statuses for c in coordinates]
    for row in rows:
        kind = row["coordinate"]
        match = kind == "equal"
        assert row["matches"] == match
        assert row["status"] == (row["initial"] if match else "Quarantined")
        if match:
            assert row["result"] == {"ok": True}
        elif kind == "backend-error":
            assert row["result"] == {"position": 13, "kind": "OBSERVATION_UNAVAILABLE",
                                     "message": "test backend rejected observation"}
        else:
            assert row["result"] == {"code": "SESSION_HISTORY_MOVED",
                                     "message": "the established exact parent is no longer current"}


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    trial, baseline = verify_capture(files, load)
    verify_proofs(files, load)
    verify_native(files, load, trial, baseline)
    print("Verified 10 fresh Session proof roots, 35 native guard outcomes and 84 existing tests.")
