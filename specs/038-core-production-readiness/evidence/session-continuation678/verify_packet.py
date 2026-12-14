"""Verify the exact Session continuation proof and native lookup counts."""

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
    assert index["format"] == "core038.session-continuation678.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage678.tar.xz.part{position:02d}"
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


TRIAL = "a4e7e405dfdbe53f7503b10cbffc6ee46d2f35f9"
OWNER = "crates/behavior-store/src/store/session.rs"
DOCUMENTS = "crates/behavior-store/src/documents.rs"
PACKAGE = "DirectSessionContinuation677"


def verify_capture(files, load):
    baseline = load("capture/baseline.json")
    trial = load("capture/subject.json")
    assert (baseline["tree"], baseline["commit"]) == (TREE, COMMIT)
    assert (trial["baseline_tree"], trial["baseline_commit"], trial["tree"]) == (TREE, COMMIT, TRIAL)
    assert re.findall(rb"^diff --git a/(.+?) b/(.+?)$", files["capture/source.patch"], re.M) == [
        (OWNER.encode(), OWNER.encode())]
    scope = load("capture/scope-with-format.json")
    result = load("capture/result-with-format.json")
    name = PACKAGE.removeprefix("Direct")
    raw = files[f"capture/{name}.llbc"]
    acquisition = load(f"capture/{name}-receipt.json")
    assert scope["trial"] == result["trial"] == trial and result["exit"] == 0
    assert acquisition["exit"] == 0 and acquisition["input_tree"] == trial["tree"]
    assert acquisition["intermediate"] == result["ir"] == binding(raw)
    for label in (name, PACKAGE):
        receipt = load(f"capture/{label}-receipt.json")
        assert receipt["exit"] == 0 and receipt["stop"] is None
        for stream in ("stdout", "stderr"):
            assert receipt[stream] == binding(files[f"capture/{label}.{stream}"])
    ir = json.loads(raw)
    options = ir["translated"]["options"]
    assert options["start_from"] == scope["start_from"] and options["opaque"] == scope["opaque"]
    assert not ir["has_errors"] and not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for path, digest in scope["exact_sources"].items():
        source = files[f"source/{path}"]
        assert digest == {"blob": blob(source), "binding": binding(source)}
        if path in (OWNER, DOCUMENTS):
            [entry] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_store"
                       and row["name"].get("Local") == path]
            assert entry["contents"].encode() == source
    for name, digest in result["products"].items():
        assert binding(files["generated/" + name]) == digest
    return trial, baseline


def verify_proofs(files, load):
    mount = load("proof/mount.json")["modules"]
    assert set(mount) == {"Types", "FunsExternal", "Funs"}
    for name, recorded in mount.items():
        upstream = name + ("_Template" if name.endswith("External") else "") + ".lean"
        assert recorded["raw"] == binding(files[f"generated/{upstream}"])
        assert recorded["mounted"] == binding(files[f"proof/project/{PACKAGE}/{name}.lean"])
    emitted = files[f"proof/project/{PACKAGE}/Funs.lean"]
    for name in ("history_matches", "continuation_is_current", "require_observed_head"):
        assert b"\ndef store.session." + name.encode() + b"\n" in emitted
    per_root = load("proof/continuation-proof-axioms.json")
    closure = set(load("proof/continuation-kernel-axioms.json")["closure"])
    roles = re.findall(rb"^#check (\S+)$", files["proof/project/SessionContinuationChecks.lean"], re.M)
    assert len(roles) == 9 and {name.decode() for name in roles} == set(per_root)
    assert set().union(*(set(values) for values in per_root.values())) <= closure
    assert not any(name.split(".")[-1] in ("sorryAx", "continuation_is_current", "history_matches") for name in closure)
    for label, code, marker in (
        ("session-continuation-kernel", 0, b"Fresh default kernel accepted 9 roots"),
        ("session-continuation-wrong-proof", 1, b"declaration type mismatch, 'SessionContinuation.exactCurrentHistory'"),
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
    emitted = [json.loads(row.split(b" ", 1)[1]) for row in log.splitlines()
               if row.startswith(b"CONTINUATION_OBSERVATION ")]
    assert rows == emitted and len(rows) == proof["cases"] == 9
    states = ("equal", "different-record", "unavailable")
    assert [(row["event"], row["head"]) for row in rows] == [(event, head) for event in states for head in states]
    for row in rows:
        lookups = int(row["event"] == "equal")
        assert row["lookups"] == lookups and row["current"] == (lookups == 1 and row["head"] == "equal")
    assert sum(row["lookups"] for row in rows) == 3
    assert sum(row["current"] for row in rows) == 1


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    trial, baseline = verify_capture(files, load)
    verify_proofs(files, load)
    verify_native(files, load, trial, baseline)
    print("Verified 9 fresh continuation roots, 9 exact lookup outcomes and 84 existing tests.")
