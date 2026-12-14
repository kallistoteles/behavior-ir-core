"""Verify the exact combined Rust capture, mounted definitions and fresh Lean replay."""

import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile

ROOT = Path(__file__).resolve().parent
TREE = "f991097c41674442399c5141b2b660d536ddb47b"
COMMIT = "99f2e724b1f12222a1bbc53a0d779a8625e4dcf5"
PACKAGE = "DirectAssemblyWithSemanticPhases672"
MODULES = ("TypesExternal", "Types", "FunsExternal", "Funs")
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}



def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def read_archive():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.semantic-assembly672.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage672.tar.xz.part{position:02d}"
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
    subject = load("capture/subject.json")
    assert (subject["tree"], subject["commit"]) == (TREE, COMMIT)
    scope = load("capture/scope-with-format.json")
    first = load("capture/result-with-format.json")
    retry = load("capture/retry-result.json")
    raw = files[f"capture/{PACKAGE}.llbc"]
    assert scope["trial"] == first["trial"] == retry["subject"] == subject
    assert first["exit"] == 137 and first["products"] == {} and retry["exit"] == 0
    assert first["ir"] == retry["input"] == binding(raw)
    ir = json.loads(raw)
    assert not ir["has_errors"]
    options = ir["translated"]["options"]
    assert options["start_from"] == scope["start_from"] and options["opaque"] == scope["opaque"]
    assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for name in ("declared_reads", "check_representability"):
        owner = "crate::admit::typecheck::" + name
        assert owner in scope["start_from"] and owner not in scope["opaque"]
    for name, receipt in scope["exact_sources"].items():
        source = files["source/" + name]
        assert receipt == {"blob": blob(source), "binding": binding(source)}
        [entry] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                   and row["name"].get("Local") == name]
        assert entry["contents"].encode() == source
    for name in ("DirectAssemblyWithSemanticPhases671", PACKAGE):
        receipt = load(f"capture/{name}-receipt.json")
        assert receipt["exit"] == (0 if name == PACKAGE else 137)
        for stream in ("stdout", "stderr"):
            assert receipt[stream] == binding(files[f"capture/{name}.{stream}"])
    for name, digest in retry["products"].items():
        assert binding(files["generated/" + name]) == digest
    return subject


def verify_proofs(files, load):
    mount = load("proof/assembly-mount.json")
    for item in MODULES:
        upstream = item + ("_Template" if item.endswith("External") else "") + ".lean"
        assert mount[item]["original"] == binding(files[f"generated/{upstream}"])
        assert mount[item]["mounted"] == binding(files[f"proof/project/{PACKAGE}/{item}.lean"])
    for name, row in load("proof/rebindings.json").items():
        source = files[f"proof/project/{name}.lean"]
        receipt = load(f"proof/logs/joined-semantic-{name}.json")
        assert receipt["exit"] == 0 and row["mounted"] == receipt["source"] == binding(source)
    emitted = files[f"proof/project/{PACKAGE}/Funs.lean"]
    for name in (b"declared_reads", b"check_representability"):
        assert b"\ndef admit.typecheck." + name + b"\n" in emitted
    per_root = load("proof/semantic-proof-axioms.json")
    closure = set(load("proof/semantic-kernel-axioms.json")["closure"])
    roles = re.findall(rb"^#check (\S+)$", files["proof/project/SemanticAssemblyChecks.lean"], re.M)
    assert len(roles) == 20 and {name.decode() for name in roles} == set(per_root)
    assert set().union(*(set(values) for values in per_root.values())) <= closure
    assert not any(name.split(".")[-1] in ("sorryAx", "check_representability", "declared_reads", "module_hash")
                   for name in closure)
    for label, exit_code, marker in (
        ("joined-semantic-SemanticAssembly", 1, b"Application type mismatch"),
        ("joined-semantic-SemanticAssembly-retry1", 0, b""),
        ("semantic-assembly-kernel", 0, b"Fresh default kernel accepted 20 roots"),
        ("semantic-assembly-wrong-proof", 1, b"declaration type mismatch, 'SemanticAssembly.exactPublicAdmission'"),
    ):
        location = f"proof/logs/{label}"
        log = files[location + ".log"]
        receipt = load(location + ".json")
        assert receipt["exit"] == exit_code and receipt["log"] == binding(log) and marker in log


def verify_native(files, load, subject):
    results = load("native/result.json")
    observer = load("native/observer-receipt.json")
    assert results["subject"] == observer["subject"] == subject
    assert results["observer"] == observer["observed"]["original"]["executable"]
    prior = results["prior"]
    archived = load("native/prior-result.json")
    assert prior["cases"] == archived["inputs"] == binding(files["native/prior-inputs.json"])
    assert prior["result"] == archived["runs"]["pass"]["output"] == binding(files["native/prior-frozen.jsonl"])
    assert prior["counts"] == archived["counts"]
    assert len(files["native/prior-frozen.jsonl"].splitlines()) == 49
    fresh = results["combined"]
    assert fresh["cases"] == binding(files["native/combined.json"])
    assert fresh["output"] == binding(files["native/combined.jsonl"])
    fixtures = load("native/combined.json")
    products = files["native/combined.jsonl"].splitlines()
    assert len(fixtures) == len(products) == len(fresh["expected"]) == 6
    for fixture, row in zip(fixtures, map(json.loads, products), strict=True):
        label = fixture["path"]
        assert row["path"] == label and row["text_admission"] == row["wire_admission"]
        expected = fresh["expected"][label]
        report = json.loads(row["text_admission"]["report"])
        assert report["ok"] == (not expected) and report["errors"] == expected
        if expected:
            assert report == {"ok": False, "errors": expected, "evaluation_order": [], "items": {}}
            assert row["text_admission"]["module_debug"] is None
    assert fresh["expected"]["map-order-input-reversed"] == fresh["expected"]["map-order-input-canonical"]


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    subject = verify_capture(files, load)
    verify_proofs(files, load)
    verify_native(files, load, subject)
    print("Verified 20 fresh semantic-assembly proofs, 49 exact archived outputs and six directed native cases.")
