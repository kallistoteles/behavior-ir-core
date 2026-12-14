"""Verify the finite Sum transfer, proof roots and exact native bounds."""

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
    assert index["format"] == "core038.finite-sum-bounds683.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage683.tar.xz.part{position:02d}"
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
    receipt = load("previous/readback.json")
    assert receipt["commit"] == "aaf557fdae0e8b634cc17f7100078e1eea356f0b"
    subject = load("capture/subject.json")
    report = load("capture/result-with-format.json")
    scope = load("capture/scope-with-format.json")
    assert subject == report["trial"] == scope["trial"] and subject["tree"] == TRIAL
    bounds = "crates/behavior-core/src/admit/bounds.rs"
    source = files["source/bounds.rs"]
    assert scope["exact_sources"][bounds] == {"blob": blob(source), "binding": binding(source)}
    assert binding(source) == previous["files"]["source/match/" + bounds]
    for location in ("subject.json", "scope-with-format.json", "result-with-format.json"):
        assert binding(files["capture/" + location]) == previous["files"]["capture/match/" + location]
    for name in ("Funs.lean", "FunsExternal_Template.lean", "TypesExternal_Template.lean"):
        captured = files["capture/generated/" + name]
        assert binding(captured) == report["products"][name] == previous["files"]["capture/match/generated/" + name]
    for role, name in (("finalize", "FinalizeBounds"), ("raw-parent", "CheckedParentBounds"), ("sum", "SumTransfer")):
        record = load(f"scripts/{role}-binding.json")
        assert record["subject"] == subject and record["generated"] == report["products"]["Funs.lean"]
        assert record["proof"] == binding(files[f"proof/project/{name}.lean"])

    raw = files["capture/generated/Funs.lean"].decode().split("\ndef admit.bounds.complete_facts\n", 1)[1]
    start = "  let ek ← semantic.expr.Expr.impl.kind e\n"
    flag = "  let b := core.option.Option.is_none error2\n"
    parent = start + raw.split(start, 1)[1].split("\npartial_fixpoint", 1)[0]
    initial, checked = parent.split(flag, 1)
    finalize = files["proof/project/FinalizeBounds.lean"].decode()
    finalized = flag + finalize.split(flag, 1)[1].split("\ndef refusal", 1)[0]
    assert finalized.strip() == (flag + checked).strip()
    raw_proof = files["proof/project/CheckedParentBounds.lean"].decode()
    assert (start + raw_proof.split(start, 1)[1].split("  ok (ek, error2, r)\n", 1)[0]) == initial
    _, folded = parent.split("        | semantic.expr.FoldOp.Sum =>\n", 1)
    component = folded.split("        | semantic.expr.FoldOp.Min =>\n", 1)[0].split()
    transfer = files["proof/project/SumTransfer.lean"].decode()
    actual = transfer.split("def actualSum", 1)[1].split(":= do\n", 1)[1].split("def actualDecimalSum", 1)[0].split()
    assert actual == component
    return subject


def verify_proofs(files, load):
    per_root = load("proof/sum-bounds-proof-axioms.json")
    closure = set(load("proof/sum-bounds-kernel-axioms.json")["closure"])
    roots = set(re.findall(r"^#check (\S+)$", files["proof/project/SumBoundChecks.lean"].decode(), re.M))
    expected = {
        "FinalizeBounds.exactFinalize", "FinalizeBounds.firstNumericDiagnosticIff",
        "CheckedParentBounds.exactCheckedParent", "CheckedParentBounds.comparesBeforeReset",
        "NumericPrimitives.exactDecimalPowerBits", "FiniteDecimalBounds.acceptedFiniteSumBound",
        "SumTransfer.exactRawSum", "SumTransfer.exactSum", "SumTransfer.missingScaleCannotPass",
        "SumTransfer.missingCoefficientCannotPass", "SumTransfer.approvedFiniteParentBound",
        "SumTransfer.approvedFinitePublicSum",
    }
    assert roots == expected == set(per_root)
    assert set().union(*(set(values) for values in per_root.values())) <= closure
    assert not ({"sorryAx", "behavior_core.admit.bounds.complete_facts",
                 "behavior_core.admit.bounds.representation_safety",
                 "behavior_core.admit.bounds.pow10_bits"} & closure)
    for label, code, marker in (
        ("sum-bounds-fresh-kernel", 0, b"Fresh default kernel accepted 12 roots"),
        ("sum-bounds-wrong-proof", 1, b"declaration type mismatch, 'SumTransfer.approvedFinitePublicSum'"),
        ("sum-bounds-capped-unknown", 1, b"unsolved goals"),
    ):
        base = f"proof/logs/{label}"
        log = files[base + ".log"]
        receipt = load(base + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    proof = files["proof/project/SumTransfer.lean"]
    sentinel = b"| _, _ => { nb := word wordLimit, db := word wordLimit, scale := none, cd := none }"
    assert proof.count(sentinel) == 1
    assert files["proof/project/CappedUnknownSum.lean"] == proof.replace(
        sentinel, sentinel.replace(b"word wordLimit", b"word representationLimit")
    )


def native_expected(fixtures):
    [case] = fixtures
    assert case["case"] == "numeric_sums"
    expected = {}
    for row in case["input"]["derived"]:
        identifier, folded = row["name"], row["body"]["body"]
        if identifier.startswith("finite_"):
            assert folded["op"] == "lit" and folded["type"] == {"t": "decimal"}
            normalized = Decimal(folded["value"]).normalize()
            fraction = Fraction(normalized)
            scale = max(0, -normalized.as_tuple().exponent)
            denominator = 10 ** scale
            coefficient = abs(fraction) * denominator
            assert coefficient.denominator == 1
            digits = len(str(coefficient.numerator)) + 20
            num = max(4 * digits, max(1, abs(fraction.numerator).bit_length()) + 64)
            expected[identifier] = [[num, denominator.bit_length(), scale, digits], None]
        elif identifier == "integer_minimum":
            assert folded["value"] == -(1 << 63)
            expected[identifier] = [[64, 1, 0, 19], None]
        else:
            assert identifier == "unshared_denominators" and folded["op"] == "div"
            expected[identifier] = [[2**32 - 1, 2**32 - 1, None, None], "exact_representation_not_justified"]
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
    print("Verified 12 fresh numeric proof roots and 9 exact native sum bounds and verdicts.")
