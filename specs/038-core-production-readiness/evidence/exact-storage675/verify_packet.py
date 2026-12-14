"""Verify the exact native classification and exact storage traversal proofs."""

import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile

ROOT = Path(__file__).resolve().parent
TREE = "f991097c41674442399c5141b2b660d536ddb47b"
COMMIT = "99f2e724b1f12222a1bbc53a0d779a8625e4dcf5"
PACKAGE = "DirectStorageTraversal675"
MODULES = ("TypesExternal", "Types", "FunsExternal", "Funs")
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}



def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def read_archive():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.exact-storage675.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage675.tar.xz.part{position:02d}"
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
    result = load("capture/result-with-format.json")
    assert subject == scope["trial"] == result["trial"] and result["exit"] == 0
    name = PACKAGE.removeprefix("Direct")
    raw = files[f"capture/{name}.llbc"]
    capture = load(f"capture/{name}-receipt.json")
    assert capture["exit"] == 0 and capture["input_tree"] == TREE
    assert result["ir"] == capture["intermediate"] == binding(raw)
    for label in (name, PACKAGE):
        receipt = load(f"capture/{label}-receipt.json")
        assert receipt["exit"] == 0 and receipt["stop"] is None
        for stream in ("stdout", "stderr"):
            assert receipt[stream] == binding(files[f"capture/{label}.{stream}"])
    ir = json.loads(raw)
    options = ir["translated"]["options"]
    assert options["start_from"] == scope["start_from"] and options["opaque"] == scope["opaque"]
    assert not ir["has_errors"] and not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for name, receipt in scope["exact_sources"].items():
        source = files["source/" + name]
        assert receipt == {"blob": blob(source), "binding": binding(source)}
        if not name.endswith("/resolve.rs"):
            [entry] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                       and row["name"].get("Local") == name]
            assert entry["contents"].encode() == source
    for name, digest in result["products"].items():
        assert binding(files["generated/" + name]) == digest
    return subject


def verify_proofs(files, load):
    mount = load("proof/mount.json")["modules"]
    for item in MODULES:
        upstream = item + ("_Template" if item.endswith("External") else "") + ".lean"
        assert mount[item]["raw"] == binding(files[f"generated/{upstream}"])
        assert mount[item]["mounted"] == binding(files[f"proof/project/{PACKAGE}/{item}.lean"])
    for name, row in load("proof/rebindings.json").items():
        receipt = load(f"proof/logs/rebound-storage-{name}.json")
        assert receipt["exit"] == 0 and row["mounted"] == receipt["source"] == binding(files[f"proof/project/{name}.lean"])
    emitted = files[f"proof/project/{PACKAGE}/Funs.lean"]
    transparent = ("unrepresentable_store", "record_representation_facts", "creation_store_problem", "check_representability")
    for name in transparent:
        assert b"\ndef admit.typecheck." + name.encode() + b"\n" in emitted
    per_root = load("proof/storage-proof-axioms.json")
    closure = set(load("proof/storage-kernel-axioms.json")["closure"])
    roles = re.findall(rb"^#check (\S+)$", files["proof/project/StorageTraversalChecks.lean"], re.M)
    assert len(roles) == 17 and {name.decode() for name in roles} == set(per_root)
    assert set().union(*(set(values) for values in per_root.values())) <= closure
    assert not any(name.split(".")[-1] in (*transparent, "sorryAx") for name in closure)
    for label, code, marker in (
        ("storage-traversal-kernel", 0, b"Fresh default kernel accepted 17 roots"),
        ("storage-traversal-wrong-proof", 1, b"declaration type mismatch, 'StorageClassification.exactClassifier'"),
    ):
        location = f"proof/logs/{label}"
        log = files[location + ".log"]
        receipt = load(location + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log


def expected(target, limit, scale, digits):
    if target == "decimal":
        return None
    places = "unboundedly many" if scale is None else f"up to {scale}"
    if target == "nominal" and limit is not None:
        return None if scale is not None and scale <= limit else (
            f"the exact value may have {places} decimal places, `Amount` has {limit}")
    if scale is None or digits is None or scale > 28:
        return f"the exact value may have {places} decimal places, decimals have at most 28"
    return None if digits <= 28 else f"the exact value may need {digits} significant digits, decimals have 28"


def verify_native(files, load, subject):
    result = load("native/result.json")
    assert result["subject"] == load("native/subject.json") == subject
    patch = files["native/source.patch"]
    assert result["source_patch"] == binding(patch)
    assert len(re.findall(rb"^diff --git ", patch, re.M)) == 1
    assert not re.search(rb"^-(?!-- )", patch, re.M)
    add = re.findall(rb"^\+(?!\+\+ )(.*)$", patch, re.M)
    assert b"\n".join(add) + b"\n" == files["native/observe_storage.rs"]
    log = files["native/native-exact.log"]
    assert result["run"]["exit"] == 0 and result["run"]["log"] == binding(log)
    assert b"test result: ok. 1 passed; 0 failed" in log
    assert b"running 0 tests" in files["native/native.log"]
    observed = files["native/observed.jsonl"]
    assert result["observed"] == binding(observed)
    rows = list(map(json.loads, observed.splitlines()))
    emitted = [json.loads(line.split(b" ", 1)[1]) for line in log.splitlines() if line.startswith(b"STORAGE_OBSERVATION ")]
    assert rows == emitted and len(rows) == result["cases"] == 294
    keys = [(row["target"], row["target_scale"], row["value_scale"], row["coefficient_digits"]) for row in rows]
    coordinates = (None, 0, 2, 3, 28, 29, 2**32-1)
    targets = (("decimal", None), ("dimensionless", None), ("nominal", None), ("nominal", 0), ("nominal", 2), ("nominal", 28))
    assert keys == [(*target, scale, digits) for target in targets for scale in coordinates for digits in coordinates]
    for key, row in zip(keys, rows, strict=True):
        assert row["diagnostic"] == expected(*key)
    assert sum(row["diagnostic"] is None for row in rows) == result["lossless"] == 130
    assert sum(row["diagnostic"] is not None for row in rows) == result["lossy"] == 164
    public = load("prior-native/result.json")
    assert public["subject"] == subject
    assert public["combined"]["cases"] == binding(files["prior-native/combined.json"])
    assert public["combined"]["output"] == binding(files["prior-native/combined.jsonl"])


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    subject = verify_capture(files, load)
    verify_proofs(files, load)
    verify_native(files, load, subject)
    print("Verified 17 fresh storage proof roots and 294 exact native classifier outcomes.")
