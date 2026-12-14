"""Verify the exact Rust arithmetic and Decimal conversion, proof roots and exact native bounds."""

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
    assert index["format"] == "core038.exact-runtime686.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage686.tar.xz.part{position:02d}"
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
    assert preceding["format"] == "core038.fallback-sum685.v1"
    assert load("previous/remote-readback.json")["commit"] == "ec78b4515a13806df56be70d5f38187b34714b8b"
    report = load("capture/result-with-format.json")
    scope = load("capture/scope-with-format.json")
    subject = load("capture/subject.json")
    ir = load("capture/ExactArithmetic686-receipt.json")
    assert report["exit"] == ir["exit"] == 0
    assert subject == report["trial"] == scope["trial"] and subject["tree"] == ir["input_tree"] == TRIAL
    assert report["ir"] == ir["intermediate"]
    assert set(scope["start_from"]) == {f"crate::exact::_::{root}" for root in ("add", "checked", "bits", "to_dec")}
    for name in ("exact.rs", "decimal.rs"):
        raw = files["source/" + name]
        assert scope["exact_sources"]["crates/behavior-core/src/" + name] == {"blob": blob(raw), "binding": binding(raw)}
    assert b"pub const MAX_BITS: u64 = 511;" in files["source/exact.rs"]
    assert blob(files["contract/numeric-contract004.md"]) == "2639d3e975cbfb39f02e4109031bb7e3f45c0562"
    assert b"512-bit check" in files["contract/numeric-contract004.md"]
    mounted = load("proof/mount.json")
    assert mounted["replacements"] == {}
    for module, data in mounted["modules"].items():
        name = module + ("_Template" if module.endswith("External") else "") + ".lean"
        assert data["raw"] == data["mounted"] == report["products"][name] == binding(files["capture/generated/" + name])
    return subject


def verify_proofs(files, load):
    per_root = load("proof/exact-runtime-proof-axioms.json")
    closure = set(load("proof/exact-runtime-kernel-axioms.json")["closure"])
    roots = set(re.findall(r"^#check (\S+)$", files["proof/project/ExactRuntimeChecks.lean"].decode(), re.M))
    expected = {
        "ExactRuntime.bits_le", "ExactRuntime.exactBitSizes", "ExactRuntime.exactCheck",
        "ExactRuntime.acceptedAddition", "ExactRuntime.refusesOversizedAddition",
        "ExactRuntime.accumulatedPrefixes", "ExactRuntime.emittedBoundsSuffice", "ExactRuntime.stopsAtFirstOversized",
        "ExactToDecimal.absentFiniteExpansion", "ExactToDecimal.refusesInvalidCandidate", "ExactToDecimal.checkedCandidate",
    }
    assert roots == expected == set(per_root)
    assert set().union(*(set(values) for values in per_root.values())) <= closure
    external = set()
    for module in ("TypesExternal", "FunsExternal"):
        file = f"capture/generated/{module}_Template.lean"
        external |= set(re.findall(r"^axiom\s+([\w.]+)", files[file].decode(), re.M))
    assert closure <= external | {"Classical.choice", "Quot.sound", "propext"}
    assert not ({"sorryAx", "behavior_core.exact.Exact.checked", "behavior_core.exact.Exact.add",
                 "behavior_core.exact.Exact.to_dec"} & closure)
    for label, code, marker in (
        ("exact-runtime-fresh-kernel", 0, b"Fresh default kernel accepted 11 roots"),
        ("exact-runtime-wrong-proof", 1, b"declaration type mismatch, 'ExactRuntime.emittedBoundsSuffice'"),
        ("exact-runtime-wrong-bound", 1, b"unsolved goals"),
    ):
        base = f"proof/logs/{label}"
        log = files[base + ".log"]
        receipt = load(base + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    for name, label in (("ExactRuntime", "exact-runtime-7"), ("ExactToDecimal", "exact-to-decimal-5")):
        proof = files[f"proof/project/{name}.lean"]
        compilation = load(f"proof/logs/{label}.json")
        assert compilation["source"] == binding(proof) and compilation["exit"] == 0
    proof = files["proof/project/ExactRuntime.lean"]
    original = "value.num.natAbs < 2 ^ 511 ∧ value.den < 2 ^ 511".encode()
    assert proof.count(original) == 1
    assert files["proof/project/WiderExactRuntime.lean"] == proof.replace(original, original.replace(b"511", b"512"))


def finite_decimal(value):
    residual = value.denominator
    exponents = []
    for prime in (2, 5):
        exponent = 0
        while residual % prime == 0:
            residual //= prime
            exponent += 1
        exponents.append(exponent)
    if residual != 1:
        return None
    scale = max(exponents)
    mantissa = abs(value.numerator) * 10**scale // value.denominator
    digits = str(mantissa).zfill(scale + 1)
    unsigned = digits[:-scale] + "." + digits[-scale:] if scale else digits
    return ("-" if value < 0 else "") + unsigned, mantissa, scale


def calculate(case):
    prefixes = []
    value = Fraction()
    for index, term in enumerate(case["terms"]):
        value += Fraction(term)
        nbits = abs(value.numerator).bit_length()
        dbits = value.denominator.bit_length()
        if max(nbits, dbits) > 511:
            return {"case": case["name"], "prefixes": prefixes, "first_error": {"index": index, "kind": "ExactBound"},
                    "decimal": None}
        text = finite_decimal(value)
        rendered = text[0] if text else f"{value.numerator}/{value.denominator}"
        prefixes.append([rendered, nbits, dbits])
    text = finite_decimal(value)
    decimal = {"value": text[0]} if text and text[2] <= 28 and text[1] < 10**28 else {"error": "NotRepresentable"}
    return {"case": case["name"], "prefixes": prefixes, "first_error": None, "decimal": decimal}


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
        expected = [calculate(case) for case in load(base + "fixtures.json")]
        assert len(observed) == result["cases"] == len(expected) == 19
        assert observed == expected == load(base + "expected.json")
        by_case = {row["case"]: row for row in observed}
        assert by_case["positive_numerator_511_bits"]["prefixes"][0][1] == 511
        assert by_case["positive_first_failure"]["first_error"] == {"index": 1, "kind": "ExactBound"}
        assert by_case["denominator_first_failure"]["first_error"] == {"index": 1, "kind": "ExactBound"}
        assert by_case["decimal_magnitude_overflow"]["first_error"] is None
        assert by_case["decimal_magnitude_overflow"]["decimal"] == {"error": "NotRepresentable"}
    assert files["native/original/observed.jsonl"] == files["native/match/observed.jsonl"]


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    subject = verify_source(files, load)
    verify_proofs(files, load)
    verify_native(files, load, subject)
    print("Verified 11 fresh proof roots and 19 exact Rust arithmetic and conversion observations.")
