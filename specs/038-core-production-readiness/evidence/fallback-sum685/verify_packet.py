"""Verify the exact fallback sum proof, proof roots and exact native bounds."""

import hashlib
import io
import json
from decimal import Decimal
from fractions import Fraction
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
    assert index["format"] == "core038.fallback-sum685.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage685.tar.xz.part{position:02d}"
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


def verify_source(files, load):
    preceding = load("previous/archive-index.json")
    assert preceding["format"] == "core038.decimal-fallback684.v1"
    remote = load("previous/remote-readback.json")
    assert remote["commit"] == "c9d9dbfdbcc5aab22a4d19487da54efa4b3d6b24"
    report = load("capture/result-with-format.json")
    assert report["exit"] == 0 and report["trial"]["tree"] == TRIAL
    for name in ("capture/result-with-format.json", "capture/generated/Funs.lean",
                 "proof/project/FallbackTransfer.lean", "proof/project/SumTransfer.lean",
                 "proof/project/CompleteBoundsChildren.lean", "proof/project/VerificationBoundsTraversal.lean"):
        assert binding(files[name]) == preceding["files"][name]
    assert binding(files["capture/generated/Funs.lean"]) == report["products"]["Funs.lean"]
    return report["trial"]


def verify_proofs(files, load):
    per_root = load("proof/fallback-sum-proof-axioms.json")
    closure = set(load("proof/fallback-sum-kernel-axioms.json")["closure"])
    roots = set(re.findall(r"^#check (\S+)$", files["proof/project/FallbackSumChecks.lean"].decode(), re.M))
    expected = {
        "FallbackSum.alignedRows", "FallbackSum.visitAppend", "FallbackSum.foldsBodyLast",
        "FallbackSum.exactFallbackChild", "FallbackSum.exactAcceptedSumFacts",
        "FallbackSum.acceptedDigitsUnsaturated", "FallbackSum.approvedPublicFallbackSum",
    }
    assert roots == expected == set(per_root)
    assert set().union(*(set(values) for values in per_root.values())) <= closure
    external = set()
    for module in ("TypesExternal", "FunsExternal"):
        file = f"proof/project/DirectRepresentationSafetyJoin684/{module}.lean"
        external |= set(re.findall(r"^axiom\s+([\w.]+)", files[file].decode(), re.M))
    assert closure <= external | {"Classical.choice", "Quot.sound", "propext"}
    assert not ({"sorryAx", "behavior_core.admit.bounds.complete_facts", "behavior_core.admit.bounds.join",
                 "behavior_core.admit.bounds.representation_safety"} & closure)
    for label, code, marker in (
        ("fallback-sum-fresh-kernel", 0, b"Fresh default kernel accepted 7 roots"),
        ("fallback-sum-wrong-proof", 1, b"declaration type mismatch, 'FallbackSum.approvedPublicFallbackSum'"),
        ("fallback-sum-always-default", 1, b"Tactic `rewrite` failed"),
    ):
        base = f"proof/logs/{label}"
        log = files[base + ".log"]
        receipt = load(base + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    proof = files["proof/project/FallbackSum.lean"]
    compilation = load("proof/logs/fallback-sum-composition-5.json")
    assert compilation["source"] == binding(proof) and compilation["exit"] == 0
    assert proof.count(b"(rows.take count)") == 3
    original = b"DecimalAlignment.fallback row.1 leftScale row.2 rightScale"
    assert proof.count(original) == 1
    assert files["proof/project/DefaultOnlySum.lean"] == proof.replace(original, original.replace(b"row.1", b"none"))


def verify_frames(fixture, results, recorded):
    assert [frame["case"] for frame in results] == [case["name"] for case in fixture["cases"]]
    [derived_definition] = fixture["module"]["derived"]
    assert derived_definition["name"] == "total"
    fold = derived_definition["body"]
    assert fold["op"] == "sum" and fold["body"]["op"] == "value_or"
    assert fold["args"][0]["op"] == "where" and fold["args"][0]["body"]["field"] == "active"
    optional, fallback = fold["body"]["args"]
    assert optional["field"] == "amount" and fallback["op"] == "lit"
    default = Fraction(fallback["value"])
    right_scale = len(fallback["value"].split(".")[1])
    right_coefficient = default * 10**right_scale
    assert right_coefficient.denominator == 1
    # General decimals can need 28 whole places and 28 fractional places.
    common = max(28, right_scale)
    aligned = max(28 + common, len(str(abs(right_coefficient.numerator))) + common - right_scale)
    bits = max((10**28).bit_length(), abs(default.numerator).bit_length())
    bound = [max(4 * (aligned + 20), bits + 64), (10**common).bit_length(), common, aligned + 20]
    assert recorded["bounds"] == bound
    found = {}
    for case, frame in zip(fixture["cases"], results, strict=True):
        assert frame["diagnostic"] is None and frame["bounds"] == bound
        universe = case["request"]["facts"]["universe"][0]
        active = sorted((row["id"], row["amount"]) for row in universe["members"] if row["active"])
        expected = sum((default if amount is None else Fraction(amount) for _, amount in active), Fraction())
        record = frame["record"]
        assert record["result"] == "VALUE" and Fraction(record["value"]) == expected
        [derived] = record["derived"]
        assert derived["name"] == "total" and Fraction(derived["value"]) == expected
        [query] = record["facts"]["queries"]
        assert query["entity"] == universe["entity"] and query["members"] == [{"id": key} for key, _ in active]
        fields = record["facts"].get("fields", [])
        assert [(field["id"], field["entity"], field["field"]) for field in fields] == [
            (key, universe["entity"], "amount") for key, _ in active
        ]
        for (_, amount), field in zip(active, fields, strict=True):
            if amount is None:
                assert field["value"] is None
            else:
                assert Fraction(field["value"]) == Fraction(amount)
        found[frame["case"]] = str(expected)
    assert recorded["values"] == found
    assert Fraction(found["mixed"]) == Fraction(found["mixed_reverse_input"])
    assert Fraction(found["mixed"]) != 3 * default


def verify_native(files, load, subject):
    for role, tree in (("original", ORIGINAL), ("match", TRIAL)):
        base = f"native/{role}/"
        result = load(base + "result.json")
        build = load(base + "build.json")
        assert result["subject"] == build["subject"] and build["subject"]["tree"] == tree
        if role == "match":
            assert result["subject"] == subject
        frames = files[base + "observed.jsonl"]
        assert result["run"]["exit"] == result["link"]["exit"] == 0
        assert result["library"] == build["library"] and result["run"]["log"] == binding(frames)
        assert result["inputs"] == binding(files[base + "fixtures.json"])
        observed = list(map(json.loads, frames.splitlines()))
        assert len(observed) == result["cases"] == 9
        verify_frames(load(base + "fixtures.json"), observed, load(base + "expected.json"))
    assert files["native/original/observed.jsonl"] == files["native/match/observed.jsonl"]


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    subject = verify_source(files, load)
    verify_proofs(files, load)
    verify_native(files, load, subject)
    print("Verified 7 fresh proof roots and 9 exact public fallback sum records.")
