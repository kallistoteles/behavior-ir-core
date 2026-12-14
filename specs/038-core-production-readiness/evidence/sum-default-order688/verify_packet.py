"""Verify the lazy Sum error order and exact trial alignment, proof roots and exact native bounds."""

import hashlib
import io
import json
import re
from fractions import Fraction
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
    assert index["format"] == "core038.sum-default-order688.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage688.tar.xz.part{position:02d}"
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
MATCH = "158c995bd9e3cc06a19cb88d99e3bd9e57f3bd1a"
SPLIT = "3f0fe8dbaf17da4bc7befe413eb619624fb1b7ca"
BREAK = "852f065a5bd4d903ba4c3241004d0e3abccb73a0"
INDEX = "1f0fae0b867098b7cddcfbdddf6218dbafbee1fe"
READER = "44fc3cbe6e3c4033f5867f5f7ae49b6200914fed"


def verify_sources(files, load):
    earlier = load("previous/archive-index.json")
    assert earlier["format"] == "core038.fold-order687.v1"
    assert load("previous/remote-readback.json")["commit"] == "b0e74fe0a14960f9c52bd8df646bc07ba0e9e2c0"
    result = {}
    prior = READER
    for role, name, tree, exit_code, diagnostic in (
        ("split", "SplitOrderedSum688", SPLIT, 1, b"Early returns inside of loops are not supported yet"),
        ("break", "BreakOrderedSum688", BREAK, 2, b"Could not translate the body of function"),
    ):
        subject = load(f"trial/{role}/subject.json")
        assert subject["tree"] == tree and subject["baseline_tree"] == prior
        assert load(f"trial/{role}/baseline.json")["tree"] == prior
        prior = tree
        prefix = f"capture/{role}/"
        scope, translation = load(prefix + "scope-with-format.json"), load(prefix + "result-with-format.json")
        compiler, emitter = load(prefix + name + "-receipt.json"), load(prefix + "Direct" + name + "-receipt.json")
        assert scope["trial"] == translation["trial"] == subject and "crate::eval::sum_members" in scope["start_from"]
        assert compiler["exit"] == 0 and compiler["input_tree"] == tree and compiler["intermediate"] == translation["ir"]
        assert emitter["exit"] == translation["exit"] == exit_code
        assert diagnostic in files[prefix + "Direct" + name + ".stdout"]
        source = files[f"source/{role}-eval.rs"]
        assert scope["exact_sources"]["crates/behavior-core/src/eval.rs"] == {"blob": blob(source), "binding": binding(source)}
        result[role] = subject
    assert b"failure = Some(error);" in files["source/break-eval.rs"]
    indexed = load("trial/index/subject.json")
    assert indexed["tree"] == INDEX
    assert indexed["baseline_tree"] == load("trial/index/baseline.json")["tree"]
    result["index"] = indexed
    for label, pkg, subject in (
        ("step", "StepOrderedSum688", result["break"]),
        ("index", "IndexOrderedSum689", indexed),
    ):
        location = f"capture/{label}/"
        receipt = load(location + "result-with-format.json")
        scope = load(location + "scope-with-format.json")
        emit = load(location + "Direct" + pkg + "-receipt.json")
        compiler = load(location + pkg + "-receipt.json")
        assert scope["trial"] == receipt["trial"] == subject and receipt["exit"] == emit["exit"] == compiler["exit"] == 0
        assert compiler["input_tree"] == subject["tree"] and compiler["intermediate"] == receipt["ir"]
        raw = files[f"source/{'break' if label == 'step' else label}-eval.rs"]
        assert scope["exact_sources"]["crates/behavior-core/src/eval.rs"] == {"blob": blob(raw), "binding": binding(raw)}
        mounted = load(f"proof/{label}/mount.json")
        assert mounted["replacements"] == {"alloc.collections.btree.map.BTreeMap": 1}
        for module, data in mounted["modules"].items():
            file = module + ("_Template" if module.endswith("External") else "") + ".lean"
            raw_generated = files[location + "generated/" + file]
            assert data["raw"] == receipt["products"][file] == binding(raw_generated)
            if module == "TypesExternal":
                model = ("structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n"
                         "  entries : List (K × V)")
                revised, changes = re.subn(r"^axiom alloc\.collections\.btree\.map\.BTreeMap\b.*?(?=\n\n|\Z)",
                                           lambda _: model, raw_generated.decode(), flags=re.M | re.S)
                assert changes == 1 and binding(revised.encode()) == data["mounted"]
            else:
                assert data["mounted"] == data["raw"]
            if label == "index":
                entry = load(f"proof/index/logs/DirectIndexOrderedSum689-{module}.json")
                assert entry["exit"] == 0 and entry["source"] == data["mounted"]
    return result, earlier


def definition(raw, name):
    marker = re.search(r"^def\s+" + re.escape(name) + r"\b", raw, re.M)
    assert marker
    return re.split(r"\n/--|\nend behavior_core", raw[marker.start():], maxsplit=1)[0].split()


def verify_step_proofs(files, load):
    names = {
        "SumStep.integerArithmeticFits", "SumStep.integerArithmeticRefuses", "SumStep.acceptedUnscaledStep",
        "SumStep.addFailureFirst", "SumStep.fixedCheckRefusesStep", "SumStep.fixedCheckKeepsExactAccumulator",
        "SumStep.exactFinish", "SumStep.fixedFinish", "SumStep.unscaledDecimalFinish",
    }
    prefix = "proof/step/"
    used = load(prefix + "sum-step-proof-axioms.json")
    closure = set(load(prefix + "sum-step-kernel-axioms.json")["closure"])
    checks = files[prefix + "project/SumStepChecks.lean"].decode()
    assert names == set(used) == set(re.findall(r"^#check (\S+)$", checks, re.M))
    assert set().union(*(set(row) for row in used.values())) <= closure
    external = set()
    for module in ("TypesExternal", "FunsExternal"):
        file = f"capture/step/generated/{module}_Template.lean"
        external |= set(re.findall(r"^axiom\s+([\w.]+)", files[file].decode(), re.M))
    assert closure <= external | {"Classical.choice", "Quot.sound", "propext", "Aeneas.Std.core.option.Option.ok_or_else"}
    assert not ({"sorryAx", "behavior_core.eval.add_integer_sum_member", "behavior_core.eval.add_exact_sum_member",
                 "behavior_core.eval.finish_numeric_sum"} & closure)
    for label, code, marker in (
        ("sum-step-fresh-kernel", 0, b"Fresh default kernel accepted 9 roots"),
        ("sum-step-wrong-proof", 1, b"declaration type mismatch, 'SumStep.fixedCheckKeepsExactAccumulator'"),
        ("sum-step-stale-accumulator", 1, b"unsolved goals"),
    ):
        base = f"{prefix}logs/{label}"
        log = files[base + ".log"]
        receipt = load(base + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    proof = files[prefix + "project/SumStep.lean"]
    assert load(prefix + "logs/sum-step-laws-6.json")["source"] == binding(proof)
    start = b"theorem fixedCheckKeepsExactAccumulator"
    first, following = proof.split(start, 1)
    target = b"eval.add_exact_sum_member acc value ty body = ok (.Ok total) := by"
    assert following.count(target) == 1
    assert files[prefix + "project/StaleSumAccumulator.lean"] == (
        first + start + following.replace(target, target.replace(b".Ok total", b".Ok acc"), 1)
    )
    before = files["capture/step/generated/Funs.lean"].decode()
    indexed = files["capture/index/generated/Funs.lean"].decode()
    for name in ("eval.to_exact", "eval.add_integer_sum_member", "eval.add_exact_sum_member",
                 "exact.Exact.add", "exact.Exact.checked"):
        assert definition(before, name) == definition(indexed, name)
    body = definition(indexed, "eval.sum_members_loop.body")
    assert "Slice.index_usize" in body and "SumMemberReaderInst.read_member" in body
    assert "eval.SumAccumulator.add" in body
    definition(indexed, "eval.sum_members")



def derive_lazy(case):
    universe = case["request"]["facts"]["universe"][0]
    active = {row["id"]: row for row in universe["members"] if row["active"]}
    observations, problem, units = [], None, 0
    for identifier, source in sorted(active.items()):
        selected = source["amount"]
        observations.append([identifier, "amount", selected])
        if selected is None:
            denominator = source["divisor"]
            observations.append([identifier, "divisor", denominator])
            if not denominator:
                problem = "division by zero"
                break
            assert denominator == 1
            cents = 100
        else:
            amount = Fraction(selected) * 100
            assert amount.denominator == 1
            cents = amount.numerator
        units += cents
        if abs(units) >= 10**28:
            problem = "numeric overflow"
            break
    return {"value": None if problem else str(Fraction(units, 100)), "problem": problem, "fields": observations,
            "members": sorted(active), "entity": universe["entity"]}


def verify_lazy(files, load, subjects):
    for role, tree in (("original", ORIGINAL), ("match", MATCH), ("break", BREAK), ("index", INDEX)):
        base = f"native/{role}/"
        observed = files[base + "observed.jsonl"]
        result = load(base + "result.json")
        build = load(base + "build.json")
        assert result["subject"] == build["subject"] and build["subject"]["tree"] == tree
        if role in {"break", "index"}:
            assert result["subject"] == subjects[role]
        assert result["run"]["exit"] == result["link"]["exit"] == 0
        assert result["library"] == build["library"] and result["run"]["log"] == binding(observed)
        fixture = load(base + "fixtures.json")
        assert result["inputs"] == binding(files[base + "fixtures.json"])
        frames = list(map(json.loads, observed.splitlines()))
        names = [case["name"] for case in fixture["cases"]]
        assert len(frames) == len(names) == result["cases"] == 7
        assert [row["case"] for row in frames] == names
        values = {case["name"]: derive_lazy(case) for case in fixture["cases"]}
        assert values == load(base + "expected.json")
        for frame in frames:
            expected, record = values[frame["case"]], frame["record"]
            assert frame["diagnostic"] is None and frame["bounds"] == [192, 7, 2, 48]
            assert frame["type"] == {"t": "nominal", "name": "Money"}
            if expected["problem"]:
                assert record["result"] == "EVALUATION_ERROR" and "value" not in record
                suffix = {
                    "numeric overflow": "$c.amount.value_or(rescale(1 / decimal($c.divisor), Money, half_even))",
                    "division by zero": "1 / decimal($c.divisor)",
                }[expected["problem"]]
                assert record["reasons"] == [{
                    "code": "EVALUATION_ERROR", "loc": {"file": "sum-lazy.ir", "line": 1},
                    "message": f"{expected['problem']} in {suffix}",
                }]
            else:
                assert record["result"] == "VALUE" and Fraction(record["value"]) == Fraction(expected["value"])
            [query] = record["facts"]["queries"]
            assert query["entity"] == expected["entity"]
            assert query["members"] == [{"id": key} for key in expected["members"]]
            fields = record["facts"].get("fields", [])
            assert [(field["id"], field["field"]) for field in fields] == [
                (key, name) for key, name, _ in expected["fields"]
            ]
            for field, (_, _, claimed) in zip(fields, expected["fields"], strict=True):
                assert field["entity"] == expected["entity"]
                actual = field["value"]
                assert (None if actual is None else Fraction(actual)) == (None if claimed is None else Fraction(claimed))
        records = {row["case"]: row["record"] for row in frames}
        assert records["absent_division_fails_first"] == records["absent_division_fails_first_reverse_transport"]
        assert observed == files["native/match/observed.jsonl"]


def verify_regression(files, load, subjects, previous):
    expected = previous["files"]["native/match/observed.jsonl"]
    for role, subject in subjects.items():
        base = f"native/fold/{role}/"
        observed = files[base + "observed.jsonl"]
        result = load(base + "result.json")
        build = load(base + "build.json")
        assert result["subject"] == build["subject"] == subject
        assert result["run"]["exit"] == result["link"]["exit"] == 0
        assert result["library"] == build["library"] and result["run"]["log"] == binding(observed)
        assert result["inputs"] == binding(files[base + "fixtures.json"])
        assert result["cases"] == 18 and binding(observed) == expected
    checked = load("tests/break/result.json")
    log = files["tests/break/tests.log"]
    assert checked["subject"] == subjects["break"] and checked["run"]["exit"] == 0
    assert checked["run"]["log"] == binding(log)
    assert log.count(b"test result: ok.") == 6


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    subjects, prior = verify_sources(files, load)
    verify_step_proofs(files, load)
    verify_lazy(files, load, subjects)
    verify_regression(files, load, subjects, prior)
    print("Verified nine Sum proofs, the extracted indexed loop, exact public read records and six scoped test suites.")
