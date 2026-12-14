"""Verify the scalar Rust extraction, fresh Lean roots and exact native observations."""

import hashlib
import io
import json
import re
from pathlib import Path, PurePosixPath
import tarfile

ROOT = Path(__file__).resolve().parent
TREE = "10f37e12d8138a59176ce9c96cd47c72f520ca3f"
COMMIT = "232148f77d38cc1b01e434e3e6b5a2f1df1c9f4d"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}



def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def read_archive():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.typed-scalar692.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage692.tar.xz.part{position:02d}"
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



def declaration(raw, name):
    marker = re.search(r"^def\s+" + re.escape(name) + r"\b", raw, re.M)
    assert marker
    return re.split(r"\n/--|\nend behavior_core", raw[marker.start():], maxsplit=1)[0].split()


def verify_source(files, load):
    prior = load("previous/archive-index.json")
    assert prior["format"] == "core038.lazy-field-sum691.v1"
    assert binding(files["source/eval.rs"]) == prior["files"]["source/eval.rs"]
    assert load("previous/remote-readback.json")["commit"] == "271619159a1b5b23098c1ca3a9df946faf54792c"
    scope = load("capture/scope-with-format.json")
    receipt = load("capture/result-with-format.json")
    compiler = load("capture/TypedLazySum691-receipt.json")
    emitter = load("capture/DirectTypedLazySum691-receipt.json")
    subject = load("capture/subject.json")
    assert receipt["trial"] == scope["trial"] == subject
    assert subject["tree"] == compiler["input_tree"] == TREE and subject["commit"] == COMMIT
    assert receipt["exit"] == compiler["exit"] == emitter["exit"] == 0
    assert compiler["intermediate"] == receipt["ir"]
    for name in ("eval.rs", "semantic/types.rs", "semantic/value.rs", "decimal.rs"):
        source = files["source/" + name]
        assert scope["exact_sources"]["crates/behavior-core/src/" + name] == {
            "blob": blob(source), "binding": binding(source)
        }
    assert b"decode_scalar(&ty, &raw).map_err(" in files["source/eval.rs"]
    assert b"pub fn decode_scalar(" in files["source/semantic/value.rs"]
    assert b"pub const MAX_DIGITS: usize = 28;" in files["source/decimal.rs"]
    assert {"crate::eval::evaluate_value_or", "crate::eval::sum_members",
            "crate::eval::read_candidate_field", "crate::semantic::value::decode_scalar"} <= set(scope["start_from"])

    raw = files["capture/generated/Funs.lean"]
    assert receipt["products"]["Funs.lean"] == binding(raw)
    assert raw.count(b"facts.FactError") == 2
    adjusted = raw.replace(b"facts.FactError", b"_root_.behavior_core.facts.FactError")
    assert adjusted == files["proof/project/QualifiedFuns.lean"]
    adjusted_receipt = load("proof/logs/DirectTypedLazySum691-Funs.json")
    connected = load("scripts/typed-field-sum-binding.json")
    assert adjusted_receipt["exit"] == 0 and adjusted_receipt["source"] == connected["generated"] == binding(adjusted)
    assert set(connected["rebound"]) == {"field-capture", "sum-borrowed-capture", "sum-full-capture", "fallback-capture"}
    proof_count = 0
    for capture, record in connected["rebound"].items():
        previous = files[f"previous/{capture}/Funs.lean"]
        assert binding(previous) == record["previous"]
        for name in record["definitions"]:
            assert declaration(previous.decode(), name) == declaration(adjusted.decode(), name)
        for proof, versions in record["proofs"].items():
            compiled = load(f"proof/logs/rebound-{proof}.json")
            assert compiled["exit"] == 0
            assert compiled["source"] == versions["combined"] == binding(files[f"proof/project/{proof}.lean"])
            proof_count += 1
    assert proof_count == 8
    return subject


def verify_proofs(files, load):
    names = {"TypedScalar." + name for name in (
        "primitiveExact", "exactDecode", "optionNull", "optionError", "exactFieldDecoder", "exactTypedReader",
        "exactTypedSum", "optionalNullPassesRecordedState", "decoderErrorPreservesRecordedState",
    )}
    observed = set(re.findall(r"^#check (\S+)$", files["proof/project/TypedScalarChecks.lean"].decode(), re.M))
    records = load("proof/typed-scalar-proof-axioms.json")
    closure = set(load("proof/typed-scalar-kernel-axioms.json")["closure"])
    assert names == set(records) == observed
    external = set()
    for template in ("TypesExternal", "FunsExternal"):
        file = f"capture/generated/{template}_Template.lean"
        external |= set(re.findall(r"^axiom\s+([\w.]+)", files[file].decode(), re.M))
    assert set().union(*(set(row) for row in records.values())) <= closure
    assert closure <= external | {"Classical.choice", "Quot.sound", "propext", "Aeneas.Std.core.option.Option.ok_or_else"}
    assert not ({"sorryAx", "behavior_core.eval.evaluate_value_or", "behavior_core.eval.sum_members",
                 "behavior_core.eval.read_candidate_field", "behavior_core.semantic.value.decode_scalar"} & closure)
    for check, code, marker in (
        ("typed-scalar-fresh-kernel", 0, "Fresh default kernel accepted 9 roots"),
        ("typed-scalar-wrong-proof", 1, "declaration type mismatch, 'TypedScalar.exactDecode'"),
        ("typed-scalar-null-control", 1, "case Option.Null"),
    ):
        base = f"proof/logs/{check}"
        log = files[base + ".log"]
        receipt = load(base + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker.encode() in log
    active = files["proof/project/TypedScalar.lean"]
    assert load("proof/logs/typed-scalar-4.json")["source"] == binding(active)
    model = b"| .Null => ok (.Ok .None)"
    assert active.count(model) == 1
    assert files["proof/project/NullBecomesFalse.lean"] == active.replace(model, b"| .Null => ok (.Ok (.Bool false))")


def verify_native(files, load, subject):
    result = load("native/result.json")
    expected = load("native/expected.json")
    fixtures = load("native/fixtures.json")
    assert result["fixtures"] == binding(files["native/fixtures.json"])
    assert len(fixtures) == len(expected) == 41
    assert [row["name"] for row in fixtures] == [row["case"] for row in expected]
    assert len({row["type"] for row in fixtures}) == 12
    original = files["native/original/observed.jsonl"]
    assert original == files["native/fallback/observed.jsonl"]
    assert [json.loads(row) for row in original.splitlines()] == expected
    for role, record in result["reports"].items():
        build = load(f"native/{role}/build.json")
        assert build["build"]["exit"] == record["run"]["exit"] == record["link"]["exit"] == 0
        assert build["library"] == record["library"] and build["subject"] == record["subject"]
        assert record["run"]["log"] == binding(original) and record["cases"] == len(expected)
    assert set(result["reports"]) == {"original", "fallback"}
    assert result["reports"]["fallback"]["subject"] == subject
    assert binding(files["native/fallback/build.json"]) == load("previous/archive-index.json")["files"]["native/build.json"]


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    subject = verify_source(files, load)
    verify_proofs(files, load)
    verify_native(files, load, subject)
    print("Verified nine fresh proof roots, 41 exact scalar results on two Rust libraries and two negative controls.")
