"""Verify the decimal fallback transfer, proof roots and exact native bounds."""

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
    assert index["format"] == "core038.decimal-fallback684.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage684.tar.xz.part{position:02d}"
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
    previous = load("previous/archive-index.json")
    receipt = load("previous/remote-readback.json")
    assert receipt["commit"] == "d00b31206ea694e306ac649487e3b26549a2ea97"
    subject = load("capture/subject.json")
    report = load("capture/result-with-format.json")
    scope = load("capture/scope-with-format.json")
    assert subject == report["trial"] == scope["trial"] and subject["tree"] == TRIAL
    bounds = "crates/behavior-core/src/admit/bounds.rs"
    source = files["source/bounds.rs"]
    assert scope["exact_sources"][bounds] == {"blob": blob(source), "binding": binding(source)}
    assert binding(source) == previous["files"]["source/bounds.rs"]
    for name in ("Funs.lean", "FunsExternal_Template.lean", "TypesExternal_Template.lean"):
        assert binding(files["capture/generated/" + name]) == report["products"][name]
    record = load("scripts/fallback-source-binding.json")
    proof = files["proof/project/FallbackTransfer.lean"]
    assert record["tree"] == TRIAL and record["generated"] == report["products"]["Funs.lean"]
    assert record["proof"] == binding(proof)
    raw = files["capture/generated/Funs.lean"].decode()
    regenerated = raw.split("\ndef admit.bounds.complete_facts\n", 1)[1]
    actual = regenerated.split("    | semantic.expr.ExprKind.ValueOr _ _ =>\n", 1)[1]
    actual = actual.split("    | semantic.expr.ExprKind.Some", 1)[0].split("      let f ← admit.bounds.join x y\n", 1)[1]
    actual = "let f ← admit.bounds.join x y\n" + actual
    actual = actual.replace(
        "ok (error1, ({ nb := i1, db := i2, scale := o, cd := o1 } :\n        admit.bounds.Facts))",
        "ok ({ nb := i1, db := i2, scale := o, cd := o1 } : admit.bounds.Facts)",
    )
    extracted = proof.decode().split("def actualFallback", 1)[1].split(":= do\n", 1)[1]
    assert "error1" not in actual and actual.split() == extracted.split("def expectedFallback", 1)[0].split()
    rebound = load("proof/join-rebound.json")
    assert len(rebound) == 13
    for name, row in rebound.items():
        assert binding(files[f"proof/project/{name}.lean"]) == row["exact"]
        proof_name = f"proof/project/{name}.lean"
        if proof_name in previous["files"]:
            assert row["previous"] == previous["files"][proof_name]
    return subject


def verify_proofs(files, load):
    per_root = load("proof/decimal-fallback-proof-axioms.json")
    closure = set(load("proof/decimal-fallback-kernel-axioms.json")["closure"])
    roots = set(re.findall(r"^#check (\S+)$", files["proof/project/FallbackChecks.lean"].decode(), re.M))
    expected = {
        "DecimalAlignment.scaleKeepsValue", "DecimalAlignment.fallbackAtCommonScale",
        "JoinTransfer.exactJoin", "FallbackTransfer.exactFallback", "FallbackTransfer.exactRawFallback",
        "FallbackTransfer.exactParentFallback", "FallbackTransfer.finiteAlternativeFitsSharedScale",
    }
    assert roots == expected == set(per_root)
    assert set().union(*(set(values) for values in per_root.values())) <= closure
    assert not ({"sorryAx", "behavior_core.admit.bounds.complete_facts",
                 "behavior_core.admit.bounds.representation_safety",
                 "behavior_core.admit.bounds.join"} & closure)
    for label, code, marker in (
        ("decimal-fallback-fresh-kernel", 0, b"Fresh default kernel accepted 7 roots"),
        ("decimal-fallback-wrong-proof", 1, b"declaration type mismatch, 'FallbackTransfer.exactParentFallback'"),
        ("decimal-fallback-unaligned", 1, b"Type mismatch"),
    ):
        base = f"proof/logs/{label}"
        log = files[base + ".log"]
        receipt = load(base + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    proof = files["proof/project/FallbackTransfer.lean"]
    expected_branch = b"some (word (DecimalAlignment.commonDigits a.val b.val c.val d.val))\n      | _, _, _, _ => none }"
    assert proof.count(expected_branch) == 1
    assert files["proof/project/UnalignedFallback.lean"] == proof.replace(
        expected_branch, expected_branch.replace(b"DecimalAlignment.commonDigits a.val b.val c.val d.val", b"max c.val d.val")
    )


def native_expected(fixtures):
    [case] = fixtures
    assert case["case"] == "decimal_fallback"

    def decode(literal):
        assert literal["op"] == "lit"
        if literal["value"] is None:
            assert literal["type"] == {"t": "option", "of": {"t": "decimal"}}
            return 0, 0, 0, 0
        assert literal["type"] == {"t": "decimal"}
        decimal = Decimal(literal["value"]).normalize()
        rational = Fraction(decimal)
        scale = max(0, -decimal.as_tuple().exponent)
        coefficient = abs(rational) * 10**scale
        assert coefficient.denominator == 1
        return max(1, abs(rational.numerator).bit_length()), rational.denominator.bit_length(), scale, len(str(coefficient.numerator))

    expected = {}
    for row in case["input"]["derived"]:
        assert row["body"]["op"] == "value_or"
        lhs, rhs = row["body"]["args"]
        if lhs["op"] == "some":
            [lhs] = lhs["args"]
        first, second = decode(lhs), decode(rhs)
        highest = max(first[2], second[2])
        digits = max(first[3] + highest - first[2], second[3] + highest - second[2])
        expected[row["name"]] = [[max(first[0], second[0]), max(first[1], second[1]), highest, digits], None]
    return expected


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
        expected = native_expected(load(base + "fixtures.json"))
        assert expected == load(base + "expected.json")
        rows = list(map(json.loads, frames.splitlines()))
        assert len(rows) == len(expected) == result["cases"] == 9
        assert {row["read"] for row in rows} == {f"read_{label}" for label in expected}
        for row in rows:
            actual = {part[0]: part[1:] for part in row["derived"]}
            assert actual == {label: facts for label, (facts, _) in expected.items()}
            assert row["diagnostic"] == expected[row["read"].removeprefix("read_")][1]
    assert files["native/original/observed.jsonl"] == files["native/match/observed.jsonl"]


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    subject = verify_source(files, load)
    verify_proofs(files, load)
    verify_native(files, load, subject)
    print("Verified 7 fresh proof roots and 9 exact native fallback bounds and verdicts.")
