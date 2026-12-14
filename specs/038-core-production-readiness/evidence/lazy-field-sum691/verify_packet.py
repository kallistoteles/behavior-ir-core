"""Verify the shared Rust extraction, seven Lean roots and exact native observations."""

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
    assert index["format"] == "core038.lazy-field-sum691.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage691.tar.xz.part{position:02d}"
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
    prior = load("previous/690/archive-index.json")
    assert binding(files["source/previous-eval.rs"]) == prior["files"]["source/eval.rs"]
    assert load("previous/690/remote-readback.json")["commit"] == "76de28febd314c89e70c3d19de7b4d47f739625a"
    scope = load("capture/scope-with-format.json")
    receipt = load("capture/result-with-format.json")
    compiler = load("capture/LazyFieldSum691-receipt.json")
    emitter = load("capture/DirectLazyFieldSum691-receipt.json")
    subject = load("source/subject.json")
    assert receipt["trial"] == scope["trial"] == load("capture/subject.json") == subject
    assert subject["tree"] == compiler["input_tree"] == TREE and subject["commit"] == COMMIT
    assert subject["baseline_tree"] == load("source/baseline.json")["tree"] == "478a17f3f9ee5d6c791ec28bd87e8576728e84be"
    assert receipt["exit"] == compiler["exit"] == emitter["exit"] == 0
    assert compiler["intermediate"] == receipt["ir"]
    source = files["source/eval.rs"]
    assert scope["exact_sources"]["crates/behavior-core/src/eval.rs"] == {"blob": blob(source), "binding": binding(source)}
    assert b"evaluate_value_or(a, d, &mut |expr: &Expr| self.eval(expr, vals, phase, reads))" in source
    assert b"Value::None => reader.read_value(default)" in source
    assert "crate::eval::evaluate_value_or" in scope["start_from"]
    assert "crate::eval::sum_members" in scope["start_from"]

    typed = load("typed-capture/scope-with-format.json")
    typed_result = load("typed-capture/result-with-format.json")
    assert typed["trial"] == typed_result["trial"] == subject
    assert typed["start_from"] == scope["start_from"] + ["crate::semantic::value::decode_scalar"]
    assert typed_result["exit"] == load("typed-capture/DirectTypedLazySum691-receipt.json")["exit"] == 0

    raw = files["capture/generated/Funs.lean"]
    assert receipt["products"]["Funs.lean"] == binding(raw)
    assert raw.count(b"facts.FactError") == 2
    adjusted = raw.replace(b"facts.FactError", b"_root_.behavior_core.facts.FactError")
    assert adjusted == files["proof/project/QualifiedFuns.lean"]
    adjusted_receipt = load("proof/logs/DirectLazyFieldSum691-Funs.json")
    connected = load("scripts/lazy-field-sum-binding.json")
    assert adjusted_receipt["exit"] == 0 and adjusted_receipt["source"] == connected["generated"] == binding(adjusted)
    assert set(connected["rebound"]) == {"field-capture", "sum-borrowed-capture", "sum-full-capture"}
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
    assert proof_count == 7
    return subject


def verify_proofs(files, load):
    names = {"LazyFallback." + name for name in (
        "exactChoice", "earlierErrorStops", "presentDoesNotReadDefault", "absentPassesReaderToDefault",
        "exactValueFromField", "exactFieldSumReader", "orderedFieldSum",
    )}
    observed = set(re.findall(r"^#check (\S+)$", files["proof/project/LazyFallbackChecks.lean"].decode(), re.M))
    records = load("proof/lazy-fallback-proof-axioms.json")
    closure = set(load("proof/lazy-fallback-kernel-axioms.json")["closure"])
    assert names == set(records) == observed
    external = set()
    for template in ("TypesExternal", "FunsExternal"):
        file = f"capture/generated/{template}_Template.lean"
        external |= set(re.findall(r"^axiom\s+([\w.]+)", files[file].decode(), re.M))
    assert set().union(*(set(row) for row in records.values())) <= closure
    assert closure <= external | {"Classical.choice", "Quot.sound", "propext", "Aeneas.Std.core.option.Option.ok_or_else"}
    assert not ({"sorryAx", "behavior_core.eval.evaluate_value_or", "behavior_core.eval.sum_members",
                 "behavior_core.eval.read_candidate_field"} & closure)
    for check, code, marker in (
        ("lazy-fallback-fresh-kernel", 0, "Fresh default kernel accepted 7 roots"),
        ("lazy-fallback-wrong-proof", 1, "declaration type mismatch, 'LazyFallback.exactChoice'"),
        ("lazy-fallback-skipped-default", 1, "case Ok.None"),
    ):
        base = f"proof/logs/{check}"
        log = files[base + ".log"]
        receipt = load(base + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker.encode() in log
    active = files["proof/project/LazyFallback.lean"]
    assert load("proof/logs/lazy-field-sum-2.json")["source"] == binding(active)
    model = b"| .Ok .None => read.read_value reached default"
    assert active.count(model) == 1
    assert files["proof/project/SkippedDefault.lean"] == active.replace(model, b"| .Ok .None => ok (.Ok .None, reached)")


def verify_native(files, load, subject):
    build = load("native/build.json")
    regression = load("fold-regression/result.json")
    assert build["subject"] == regression["subject"] == subject
    assert build["build"]["exit"] == regression["link"]["exit"] == 0
    assert regression["library"] == build["library"]
    for label, count, stage, scope in (
        ("regular", 18, 689, "native/borrowed/regular"),
        ("lazy", 7, 689, "native/borrowed/lazy"),
        ("fields", 10, 690, "native/fields"),
    ):
        run = regression["reports"][label]
        before = load(f"previous/{stage}/archive-index.json")["files"]
        native = files[f"fold-regression/{label}.jsonl"]
        assert run["cases"] == len(native.splitlines()) == count and run["run"]["exit"] == 0
        assert run["expected"] == run["run"]["log"] == before[f"{scope}/observed.jsonl"] == binding(native)
        assert run["fixture"] == before[f"{scope}/fixtures.json"]
    assert regression["reports"]["fields"]["link"]["exit"] == 0
    test = load("tests/result.json")
    log = files["tests/tests.log"]
    assert test["subject"] == subject and test["run"]["exit"] == 0 and test["run"]["log"] == binding(log)
    passed = re.findall(rb"test result: ok\. (\d+) passed; 0 failed", log)
    assert len(passed) == 8 and sum(map(int, passed)) == 76


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    subject = verify_source(files, load)
    verify_proofs(files, load)
    verify_native(files, load, subject)
    print("Verified seven fresh proof roots, 35 exact public read records and 76 native tests.")
