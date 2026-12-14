"""Verify the the common Rust extraction and ordered Sum correspondence, proof roots and exact native bounds."""

import hashlib
import io
import json
import re
from pathlib import Path, PurePosixPath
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
    assert index["format"] == "core038.ordered-sum-certificate689.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage689.tar.xz.part{position:02d}"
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


INDEX = "1f0fae0b867098b7cddcfbdddf6218dbafbee1fe"
BORROWED = "f9de24dee72c3b35345f724a5b58c28a92a6df19"


def declaration(raw, name):
    marker = re.search(r"^def\s+" + re.escape(name) + r"\b", raw, re.M)
    assert marker
    return re.split(r"\n/--|\nend behavior_core", raw[marker.start():], maxsplit=1)[0].split()


def source_binding(files, load, prefix, label, tree):
    base = prefix + "capture/"
    receipt, scope = load(base + "result-with-format.json"), load(base + "scope-with-format.json")
    compiler = load(base + label + "-receipt.json")
    emitter = load(base + "Direct" + label + "-receipt.json")
    subject = load(base + "subject.json")
    assert receipt["trial"] == scope["trial"] == subject and subject["tree"] == tree
    assert receipt["exit"] == compiler["exit"] == emitter["exit"] == 0
    assert compiler["input_tree"] == tree and compiler["intermediate"] == receipt["ir"]
    assert "crate::eval::sum_members" in scope["start_from"]
    mounted = load(prefix + "proof/mount.json")
    assert mounted["replacements"] == {"alloc.collections.btree.map.BTreeMap": 1}
    for module, data in mounted["modules"].items():
        name = module + ("_Template" if module.endswith("External") else "") + ".lean"
        raw = files[base + "generated/" + name]
        assert data["raw"] == receipt["products"][name] == binding(raw)
        if module == "TypesExternal":
            model = ("structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n"
                     "  entries : List (K × V)")
            replaced, count = re.subn(r"^axiom alloc\.collections\.btree\.map\.BTreeMap\b.*?(?=\n\n|\Z)",
                                      lambda _: model, raw.decode(), flags=re.M | re.S)
            assert count == 1 and binding(replaced.encode()) == data["mounted"]
        else:
            assert data["mounted"] == data["raw"]
    for file in ("eval.rs", "exact.rs", "decimal.rs") if not prefix else ("eval.rs",):
        raw = files[prefix + "source/" + file]
        assert scope["exact_sources"]["crates/behavior-core/src/" + file] == {"blob": blob(raw), "binding": binding(raw)}
    return subject, files[base + "generated/Funs.lean"]


def verify_sources(files, load, previous):
    indexed, generated = source_binding(files, load, "", "FullOrderedSum689", INDEX)
    borrowed, emitted = source_binding(files, load, "borrowed/", "BorrowedOrderedSum690", BORROWED)
    assert borrowed["baseline_tree"] == INDEX and load("borrowed/source/baseline.json") == indexed
    before = files["source/eval.rs"]
    assert binding(before) == previous["files"]["source/index-eval.rs"]
    borrowed_source = before.replace(b"    mut reader: impl SumMemberReader,", b"    reader: &mut impl SumMemberReader,")
    borrowed_source = borrowed_source.replace(
        b"sum_members(members, ty, body, |id: &str| per(self, id))",
        b"sum_members(members, ty, body, &mut |id: &str| per(self, id))",
    )
    assert borrowed_source == files["borrowed/source/eval.rs"] and before != borrowed_source
    rebound = load("scripts/full-sum-binding.json")
    assert rebound["generated"] == binding(generated)
    for role, name in (("index", "sum-index-capture"), ("step", "sum-step-capture")):
        entry = rebound["rebound"][name]
        previous_generated = files[f"prior-capture/{role}/Funs.lean"]
        assert entry["previous"] == binding(previous_generated) == previous["files"][f"capture/{role}/generated/Funs.lean"]
        for function in entry["definitions"]:
            assert declaration(previous_generated.decode(), function) == declaration(generated.decode(), function), function
        for proof, row in entry["proofs"].items():
            old = files[f"prior-capture/{role}/{proof}.lean"]
            new = files[f"proof/project/{proof}.lean"]
            assert row["previous"] == binding(old) and row["combined"] == binding(new)
            initial_package = b"DirectIndexOrderedSum689" if role == "index" else b"DirectStepOrderedSum688"
            assert old.replace(initial_package, b"DirectFullOrderedSum689") == new
            check = load(f"proof/logs/rebound-{proof}.json")
            assert check["exit"] == 0 and check["source"] == binding(new)
    body = " ".join(declaration(emitted.decode(), "eval.sum_members_loop.body"))
    assert "done (reader1, acc1, some error)" in body and "done (reader, acc, none)" in body
    assert b"reader1)" in emitted and b"let (reader1, acc1, failure)" in emitted
    return {"index": indexed, "borrowed": borrowed}


def replay(files, load, scope, label, checks, roots, selected, control, model, changed, module):
    prefix = scope + "proof/"
    records = load(prefix + label + "-proof-axioms.json")
    closure = set(load(prefix + label + "-kernel-axioms.json")["closure"])
    observed = set(re.findall(r"^#check (\S+)$", files[prefix + f"project/{checks}.lean"].decode(), re.M))
    assert roots == set(records) == observed
    assert set().union(*(set(row) for row in records.values())) <= closure
    external = set()
    for template in ("TypesExternal", "FunsExternal"):
        file = scope + f"capture/generated/{template}_Template.lean"
        external |= set(re.findall(r"^axiom\s+([\w.]+)", files[file].decode(), re.M))
    assert closure <= external | {"Classical.choice", "Quot.sound", "propext", "Aeneas.Std.core.option.Option.ok_or_else"}
    assert not ({"sorryAx", "behavior_core.eval.sum_members_loop.body", "behavior_core.eval.sum_members_loop",
                 "behavior_core.eval.sum_members"} & closure)
    for check, code, marker in (
        (label + "-fresh-kernel", 0, f"Fresh default kernel accepted {len(roots)} roots".encode()),
        (label + "-wrong-proof", 1, f"declaration type mismatch, '{selected}'".encode()),
        (label + "-" + control, 1, b"case cons.Err"),
    ):
        base = prefix + "logs/" + check
        log = files[base + ".log"]
        receipt = load(base + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    active = files[prefix + "project/OrderedLoop.lean"]
    assert active.count(model) == 1
    assert files[prefix + f"project/{module}.lean"] == active.replace(model, changed)


def verify_proofs(files, load):
    ordering = {
        "OrderedLoop.exactIndexedLoop", "OrderedLoop.exactOrderedSum",
        "FirstFoldError.afterSuccessfulPrefix", "FirstFoldError.firstReadError", "FirstFoldError.firstAdditionError",
        "FirstFoldError.integerFailurePreservesAccumulator", "FirstFoldError.exactFailurePreservesAccumulator",
    }
    replay(files, load, "", "full-sum", "FullSumChecks",
           ordering | {"OrderedLoop.orderedFromStart", "RationalFold.accumulatedVerifiedRows",
                       "RationalFold.boundedOrderedExactSum"},
           "RationalFold.boundedOrderedExactSum", "skipped-read-error",
           b"| .Err message => ok (acc, some message)", b"| .Err _message => visit read ty body later updated acc",
           "SkippedReadError")
    replay(files, load, "borrowed/", "borrowed-sum", "BorrowedSumChecks",
           ordering, "FirstFoldError.firstReadError", "stale-reader",
           b"| .Err message => ok (updated, acc, some message)", b"| .Err message => ok (reader, acc, some message)",
           "StaleFailedReader")
    proof = files["proof/project/RationalFold.lean"]
    check = load("proof/logs/rational-fold-2.json")
    assert check["exit"] == 0 and check["source"] == binding(proof)


def verify_native(files, load, subjects, previous):
    for role, subject in subjects.items():
        build = load(f"native/{role}/build.json")
        assert build["subject"] == subject and build["build"]["exit"] == 0
        for label, recorded, count in (("regular", "native/fold/index", 18), ("lazy", "native/index", 7)):
            base = f"native/{role}/{label}/"
            observed = files[base + "observed.jsonl"]
            result = load(base + "result.json")
            assert result["subject"] == subject
            assert result["run"]["exit"] == result["link"]["exit"] == 0
            assert result["library"] == build["library"] and result["run"]["log"] == binding(observed)
            assert result["inputs"] == binding(files[base + "fixtures.json"])
            assert result["cases"] == len(observed.splitlines()) == count
            for file in ("observed.jsonl", "fixtures.json"):
                assert binding(files[base + file]) == previous["files"][f"{recorded}/{file}"]
        test = load(f"tests/{role}/result.json")
        log = files[f"tests/{role}/tests.log"]
        assert test["subject"] == subject and test["run"]["exit"] == 0 and test["run"]["log"] == binding(log)
        passed = re.findall(rb"test result: ok\. (\d+) passed; 0 failed", log)
        assert len(passed) == 6 and sum(map(int, passed)) == 37


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    prior = load("previous/archive-index.json")
    assert prior["format"] == "core038.sum-default-order688.v1"
    assert load("previous/remote-readback.json")["commit"] == "5ece88fee900d9683e2348e47a53def763411539"
    subjects = verify_sources(files, load, prior)
    verify_proofs(files, load)
    verify_native(files, load, subjects, prior)
    print("Verified 17 fresh proof roots, both reader contracts, 25 exact public records and six native suites on each trial.")
