"""Verify the exact read admission receipts and Rust identity correspondence."""

import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile

ROOT = Path(__file__).resolve().parent
TREE = "f991097c41674442399c5141b2b660d536ddb47b"
COMMIT = "99f2e724b1f12222a1bbc53a0d779a8625e4dcf5"
PACKAGE = "DirectReadIdentitiesClone673"
MODULES = ("TypesExternal", "Types", "FunsExternal", "Funs")
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}



def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def read_archive():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.read-identities673.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage673.tar.xz.part{position:02d}"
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
    rawname = PACKAGE.removeprefix("Direct")
    raw = files[f"capture/{rawname}.llbc"]
    acquisition = load(f"capture/{rawname}-receipt.json")
    assert acquisition["exit"] == 0 and acquisition["input_tree"] == TREE
    assert result["ir"] == acquisition["intermediate"] == binding(raw)
    for name in (rawname, PACKAGE):
        receipt = load(f"capture/{name}-receipt.json")
        assert receipt["exit"] == 0 and receipt["stop"] is None
        for stream in ("stdout", "stderr"):
            assert receipt[stream] == binding(files[f"capture/{name}.{stream}"])
    ir = json.loads(raw)
    options = ir["translated"]["options"]
    assert options["start_from"] == scope["start_from"] and options["opaque"] == scope["opaque"]
    assert not ir["has_errors"] and not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for name, receipt in scope["exact_sources"].items():
        source = files["source/" + name]
        assert receipt == {"blob": blob(source), "binding": binding(source)}
        if not name.endswith(("/resolve.rs", "/wire.rs")):
            [entry] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                       and row["name"].get("Local") == name]
            assert entry["contents"].encode() == source
    for name, digest in result["products"].items():
        assert binding(files["generated/" + name]) == digest
    for variant, label in (
        ("read-item", "ReadItemAdmission673"), ("read-item-branches", "ReadItemBranches673"),
        ("read-item-context", "ReadItemContext673"), ("read-item-split2", "ReadItemSplitFinal673"),
        ("read-item-projection-branches", "ReadItemProjectionBranches673"),
    ):
        base = f"trials/{variant}/"
        trial = load(base + "subject.json")
        capture = load(base + label + "-receipt.json")
        emission = load(base + "result-with-format.json")
        denial = load(base + f"Direct{label}-receipt.json")
        assert capture["exit"] == 0 and capture["input_tree"] == trial["tree"]
        assert emission["trial"] == trial and emission["exit"] == denial["exit"] == 2 and emission["products"] == {}
        assert capture["intermediate"] == emission["ir"]
        for stream in ("stdout", "stderr"):
            assert denial[stream] == binding(files[base + f"Direct{label}.{stream}"])
        if variant == "read-item":
            assert trial == subject and capture["intermediate"] == binding(files[base + label + ".llbc"])
        else:
            assert trial["baseline_tree"] == TREE and trial["tree"] != TREE
        message = b"InterpExpansion.ml" if variant in ("read-item", "read-item-branches") else b"InterpJoin.ml"
        assert message in files[base + f"Direct{label}.stdout"]
    return subject


def verify_proofs(files, load):
    mount = load("proof/mount.json")["modules"]
    for item in MODULES:
        upstream = item + ("_Template" if item.endswith("External") else "") + ".lean"
        assert mount[item]["raw"] == binding(files[f"generated/{upstream}"])
        assert mount[item]["mounted"] == binding(files[f"proof/project/{PACKAGE}/{item}.lean"])
    emitted = files[f"proof/project/{PACKAGE}/Funs.lean"]
    for name in (b"hash.read", b"hash.admitted_projection", b"typecheck.param_triples"):
        assert b"\ndef admit." + name + b"\n" in emitted
    per_root = load("proof/read-proof-axioms.json")
    closure = set(load("proof/read-kernel-axioms.json")["closure"])
    roles = re.findall(rb"^#check (\S+)$", files["proof/project/ReadIdentityChecks.lean"], re.M)
    assert len(roles) == 14 and {name.decode() for name in roles} == set(per_root)
    assert set().union(*(set(values) for values in per_root.values())) <= closure
    assert not any(name.split(".")[-1] in ("sorryAx", "read", "admitted_projection", "param_triples") for name in closure)
    for label, code, marker in (
        ("read-identity-kernel", 0, b"Fresh default kernel accepted 14 roots"),
        ("read-identity-wrong-proof", 1, b"declaration type mismatch, 'ReadIdentityComposition.exactReadFromTypedParameters'"),
    ):
        location = f"proof/logs/{label}"
        log = files[location + ".log"]
        receipt = load(location + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log


def verify_native(files, load, subject):
    base = "native/native-public-order/"
    result = load(base + "result.json")
    routes = load("native/comparison-original/result.json")
    origin = load("native/exact-observer.json")
    assert result["subject"] == routes["subject"] == origin["subject"] == subject
    assert result["observer"] == origin["observed"]["original"]["executable"]
    assert result["fixture"] == binding(files["native/fixture.json"])
    assert result["inputs"] == binding(files[base + "inputs.json"])
    assert result["observed"] == binding(files[base + "observed.jsonl"])
    route_data = files["native/comparison-original/declared-and-ad-hoc.jsonl"]
    assert routes["read_routes"]["observation"] == binding(route_data)
    cases = load(base + "inputs.json")
    expected = result["expected"]
    assert len(cases) == len(expected) == routes["read_routes"]["cases"] == 22
    assert result["counts"] == {"accepted": 14, "refused": 8}
    for case, public, read in zip(cases, map(json.loads, files[base + "observed.jsonl"].splitlines()),
                                  map(json.loads, route_data.splitlines()), strict=True):
        label = case["path"]
        assert label == public["path"] == read["path"]
        assert public["text_admission"] == public["wire_admission"]
        wanted = expected[label]
        report = json.loads(public["text_admission"]["report"])
        assert report["errors"] == wanted["errors"]
        if wanted["errors"]:
            assert not report["ok"] and not report["items"] and not report["evaluation_order"]
            assert read["declared"] == read["ad_hoc"] == {"report": public["text_admission"]["report"]}
        else:
            calculated = hashlib.sha256(b"behavior.read.v1\0" + bytes.fromhex(wanted["read_preimage"])).hexdigest()
            assert report["ok"] and report["items"]["read:" + wanted["name"]] == wanted["read_hash"] == "sha256:" + calculated
            assert report["items"]["derived:credit"] == wanted["derived_hash"]
            declared, ad_hoc = read["declared"]["item"], read["ad_hoc"]["item"]
            assert declared == {**ad_hoc, "declared": True} and ad_hoc["declared"] is False
            assert declared["hash"] == calculated and declared["location"] == wanted["location"]


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    subject = verify_capture(files, load)
    verify_proofs(files, load)
    verify_native(files, load, subject)
    print("Verified 14 read identity proofs, 22 public and ad-hoc read cases and five exact extraction receipts.")
