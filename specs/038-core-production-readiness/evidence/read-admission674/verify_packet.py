"""Verify the exact joined read admission, identity and native comparison evidence."""

import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile

ROOT = Path(__file__).resolve().parent
TREE = "f991097c41674442399c5141b2b660d536ddb47b"
COMMIT = "99f2e724b1f12222a1bbc53a0d779a8625e4dcf5"
PACKAGE = "DirectReadItemWithIdentities674"
MODULES = ("TypesExternal", "Types", "FunsExternal", "Funs")
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}



def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def read_archive():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.read-admission674.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage674.tar.xz.part{position:02d}"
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


def verify_capture(files, load):
    baseline = load("capture/baseline.json")
    trial = load("capture/subject.json")
    assert (baseline["tree"], baseline["commit"]) == (TREE, COMMIT)
    assert (trial["baseline_tree"], trial["baseline_commit"]) == (TREE, COMMIT)
    assert trial["tree"] == "77bd3ee0a6ef6405f5107b71fa5957a82994eb1d"
    assert re.findall(rb"^diff --git a/(.+?) b/(.+?)$", files["capture/source.patch"], re.M) == [
        (b"crates/behavior-core/src/admit/typecheck.rs", b"crates/behavior-core/src/admit/typecheck.rs")
    ]
    for raw, scope_name, result_name in (
        ("ReadItemProjectionHelper674", "scope-before-hashes.json", "result-before-hashes.json"),
        (PACKAGE.removeprefix("Direct"), "scope-with-format.json", "result-with-format.json"),
    ):
        intermediate = files[f"capture/{raw}.llbc"]
        scope = load("capture/" + scope_name)
        result = load("capture/" + result_name)
        acquisition = load(f"capture/{raw}-receipt.json")
        assert trial == result["trial"] == scope["trial"] and result["exit"] == 0
        assert acquisition["exit"] == 0 and acquisition["input_tree"] == trial["tree"]
        assert result["ir"] == acquisition["intermediate"] == binding(intermediate)
        for name in (raw, "Direct" + raw):
            receipt = load(f"capture/{name}-receipt.json")
            assert receipt["exit"] == 0 and receipt["stop"] is None
            for stream in ("stdout", "stderr"):
                assert receipt[stream] == binding(files[f"capture/{name}.{stream}"])
        ir = json.loads(intermediate)
        options = ir["translated"]["options"]
        assert options["start_from"] == scope["start_from"] and options["opaque"] == scope["opaque"]
        assert not ir["has_errors"] and not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
        for name, receipt in scope["exact_sources"].items():
            source = files["source/" + name]
            assert receipt == {"blob": blob(source), "binding": binding(source)}
            [entry] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                       and row["name"].get("Local") == name]
            assert entry["contents"].encode() == source
    for name, digest in result["products"].items():
        assert binding(files["generated/" + name]) == digest
    return baseline, trial


def verify_proofs(files, load):
    mount = load("proof/mount.json")["modules"]
    for item in MODULES:
        upstream = item + ("_Template" if item.endswith("External") else "") + ".lean"
        assert mount[item]["raw"] == binding(files[f"generated/{upstream}"])
        assert mount[item]["mounted"] == binding(files[f"proof/project/{PACKAGE}/{item}.lean"])
    for name, row in load("proof/rebindings.json").items():
        receipt = load(f"proof/logs/rebound-joined-{name}.json")
        assert receipt["exit"] == 0 and row["mounted"] == receipt["source"] == binding(files[f"proof/project/{name}.lean"])
    emitted = files[f"proof/project/{PACKAGE}/Funs.lean"]
    for name in (b"hash.read", b"hash.admitted_projection", b"typecheck.param_triples",
                 b"typecheck.read_item", b"typecheck.declared_reads", b"typecheck.read_projection_digest",
                 b"typecheck.read_value_in_scope", b"typecheck.read_projection_in_scope"):
        assert b"\ndef admit." + name + b"\n" in emitted
    per_root = load("proof/joined-read-proof-axioms.json")
    closure = set(load("proof/joined-read-kernel-axioms.json")["closure"])
    roles = re.findall(rb"^#check (\S+)$", files["proof/project/JoinedReadChecks.lean"], re.M)
    assert len(roles) == 16 and {name.decode() for name in roles} == set(per_root)
    assert set().union(*(set(values) for values in per_root.values())) <= closure
    assert not any(name.split(".")[-1] in ("sorryAx", "read_item", "declared_reads", "read", "admitted_projection")
                   for name in closure)
    for label, code, marker in (
        ("joined-read-kernel", 0, b"Fresh default kernel accepted 16 roots"),
        ("joined-read-wrong-proof", 1, b"declaration type mismatch, 'JoinedReadAdmission.exactAcceptedItem'"),
    ):
        location = f"proof/logs/{label}"
        log = files[location + ".log"]
        receipt = load(location + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log


def verify_native(files, load, baseline, trial):
    baseline_result = load("native/comparison-original/result.json")
    trial_result = load("trial/result.json")
    assert baseline_result["subject"] == baseline and trial_result["subject"] == trial
    assert baseline_result["library"] != trial_result["library"]
    assert trial_result["native_build"]["exit"] == 0
    assert trial_result["native_build"]["log"] == binding(files["trial/trial-build.log"])
    original_routes = files["native/comparison-original/declared-and-ad-hoc.jsonl"]
    assert original_routes == files["trial/declared-and-ad-hoc.jsonl"]
    assert len(original_routes.splitlines()) == 22
    assert trial_result["read_routes"]["observation"] == baseline_result["read_routes"]["observation"] == binding(original_routes)
    directed = "native/native-public-order/"
    matrix = (
        ("focused", directed + "inputs.json", directed + "observed.jsonl", 22),
        ("earlier-reads", "original/earlier-inputs.json", "original/earlier-reads.jsonl", 14),
        ("creation", "original/creation-inputs.json", "original/creation.jsonl", 49),
    )
    for label, incoming, original, size in matrix:
        row = trial_result["archived_comparisons"][label]
        candidate = files["trial/" + label + ".jsonl"]
        assert row["inputs"] == binding(files[incoming]) and row["cases"] == size
        assert candidate == files[original] and row["run"]["exit"] == 0
        assert row["run"]["log"] == binding(candidate) and len(candidate.splitlines()) == size
    tests = load("trial/read-contract-tests.json")
    assert tests["subject"] == trial and tests["run"]["exit"] == 0
    assert len(tests["suites"]) == tests["observed_suites"] == 9
    log = files["trial/read-contract-tests.log"]
    assert tests["run"]["log"] == binding(log)
    results = re.findall(rb"^test result: ok\. (\d+) passed; 0 failed; 0 ignored;", log, re.M)
    assert len(results) == 9 and sum(map(int, results)) == tests["passed"] == 63


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    baseline, trial = verify_capture(files, load)
    verify_proofs(files, load)
    verify_native(files, load, baseline, trial)
    print("Verified 16 fresh joined-read proof roots, 85 exact public comparisons and 63 read tests.")
