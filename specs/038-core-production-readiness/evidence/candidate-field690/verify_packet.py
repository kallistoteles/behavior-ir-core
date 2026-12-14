"""Verify the candidate-field observations and the Rust-source correspondence, proof roots and exact native bounds."""

import hashlib
import io
from fractions import Fraction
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
    assert index["format"] == "core038.candidate-field690.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage690.tar.xz.part{position:02d}"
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
BORROWED = "f9de24dee72c3b35345f724a5b58c28a92a6df19"
TRIAL = "478a17f3f9ee5d6c791ec28bd87e8576728e84be"


def verify_source(files, load, previous):
    assert previous["format"] == "core038.ordered-sum-certificate689.v1"
    assert load("previous/remote-readback.json")["commit"] == "7a2c390ec46d95f21ccb55ed1fb53af3b85e2d7c"
    assert binding(files["source/previous-eval.rs"]) == previous["files"]["borrowed/source/eval.rs"]
    receipt = load("capture/result-with-format.json")
    scope = load("capture/scope-with-format.json")
    subject = load("capture/subject.json")
    compiler = load("capture/CandidateField690-receipt.json")
    emitter = load("capture/DirectCandidateField690-receipt.json")
    assert receipt["trial"] == scope["trial"] == subject == load("source/subject.json")
    assert subject["tree"] == TRIAL and subject["baseline_tree"] == BORROWED
    assert load("source/baseline.json")["tree"] == BORROWED
    assert set(scope["start_from"]) == {"crate::eval::select_fold_member", "crate::eval::read_candidate_field"}
    assert receipt["exit"] == compiler["exit"] == emitter["exit"] == 0
    assert compiler["input_tree"] == TRIAL and compiler["intermediate"] == receipt["ir"]
    source = files["source/eval.rs"]
    assert scope["exact_sources"]["crates/behavior-core/src/eval.rs"] == {"blob": blob(source), "binding": binding(source)}
    assert b"select_fold_member(&mut ev.candidate, &t, id);" in source
    assert b"self.eval_inner(e, vals, phase, reads)" in source
    mounted = load("proof/mount.json")
    models = {
        "alloc.collections.btree.map.BTreeMap":
            "structure alloc.collections.btree.map.BTreeMap (K : Type u) (V : Type v) (A : Type w) where\n"
            "  entries : List (K × V)",
        "serde_json.map.Map":
            "structure serde_json.map.Map (K : Type u) (V : Type v) where\n  entries : List (K × V)",
    }
    assert mounted["replacements"] == {name: 1 for name in models}
    for module, data in mounted["modules"].items():
        name = module + ("_Template" if module.endswith("External") else "") + ".lean"
        raw = files["capture/generated/" + name]
        assert data["raw"] == receipt["products"][name] == binding(raw)
        if module == "TypesExternal":
            replaced = raw.decode()
            for model, definition in models.items():
                replaced, count = re.subn(r"^axiom " + re.escape(model) + r"\b.*?(?=\n\n|\Z)",
                                          lambda _: definition, replaced, flags=re.M | re.S)
                assert count == 1
            assert binding(replaced.encode()) == data["mounted"]
        else:
            assert data["mounted"] == data["raw"]
    qualification = load("scripts/type-qualification.json")
    generated = files["capture/generated/Funs.lean"]
    assert qualification["raw"] == binding(generated)
    old, qualified = b"facts.FactError", b"_root_.behavior_core.facts.FactError"
    assert qualification["from"].encode() == old and qualification["to"].encode() == qualified
    assert generated.count(old) == qualification["occurrences"] == 2
    adjusted = generated.replace(old, qualified)
    assert adjusted == files["proof/project/QualifiedFuns.lean"]
    assert binding(adjusted) == qualification["mounted"]
    typecheck = load("proof/logs/qualified-candidate-field-functions.json")
    assert typecheck["exit"] == 0 and typecheck["source"] == binding(adjusted)
    return subject


def verify_proofs(files, load):
    names = {
        "CandidateField.selectsExactCandidate", "CandidateField.exactFieldRead",
        "CandidateField.cachedFieldNeedsNoProvider", "CandidateField.recordedFieldReadsBackExactly",
        "CandidateField.wholeFieldPrecedesFallback", "CandidateField.unavailableEntityStaysCached",
        "CandidateField.fieldFailurePreservesObservations",
    }
    prefix = "proof/"
    records = load(prefix + "candidate-field-proof-axioms.json")
    closure = set(load(prefix + "candidate-field-kernel-axioms.json")["closure"])
    observed = set(re.findall(r"^#check (\S+)$", files[prefix + "project/CandidateFieldChecks.lean"].decode(), re.M))
    assert names == set(records) == observed
    assert set().union(*(set(row) for row in records.values())) <= closure
    external = set()
    for template in ("TypesExternal", "FunsExternal"):
        file = f"capture/generated/{template}_Template.lean"
        external |= set(re.findall(r"^axiom\s+([\w.]+)", files[file].decode(), re.M))
    assert closure <= external | {"Classical.choice", "Quot.sound", "propext"}
    assert not ({"sorryAx", "behavior_core.eval.select_fold_member", "behavior_core.eval.read_candidate_field"} & closure)
    for check, code, marker in (
        ("candidate-field-fresh-kernel", 0, b"Fresh default kernel accepted 7 roots"),
        ("candidate-field-wrong-proof", 1, b"declaration type mismatch, 'CandidateField.exactFieldRead'"),
        ("candidate-field-lost-observation", 1, b"unsolved goals"),
    ):
        base = prefix + "logs/" + check
        log = files[base + ".log"]
        receipt = load(base + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    active = files[prefix + "project/CandidateField.lean"]
    assert load(prefix + "logs/candidate-field-9.json")["source"] == binding(active)
    model = b"| some saved => ok (.Ok saved, observed, fetched)"
    changed = b"| some _saved => ok (.Err (lib.owned field), observed, fetched)"
    assert active.count(model) == 1
    assert files[prefix + "project/LostObservedField.lean"] == active.replace(model, changed)


def expected_trace(case):
    entity = "MoneyRow"
    calls = [["query", entity]]
    observed = {}
    total = Fraction()
    problem = None
    ids = sorted(case["members"])
    for identifier in ids:
        calls.append(["entity", entity, identifier])
        whole, direct = case["whole"].get(identifier, {}), case["fields"].get(identifier, {})
        for attribute in ("amount", "default_value"):
            if attribute in whole:
                value = whole[attribute]
            else:
                calls.append(["field", entity, identifier, attribute])
                if attribute not in direct:
                    problem = ("UNKNOWN_FACT", f"missing provider field {identifier}.{attribute}")
                    break
                value = direct[attribute]
            observed[(entity, identifier, attribute)] = value
            if value is None:
                continue
            if not isinstance(value, (str, int)):
                problem = ("EVALUATION_ERROR", f"field fact {entity} {identifier}.{attribute}: ")
                break
            amount = 2 * Fraction(value)
            total += amount
            if max(abs(amount), abs(total)) >= 10**26:
                problem = ("EVALUATION_ERROR", "numeric overflow in ")
            break
        if problem:
            break
    fields = [[*key, raw] for key, raw in sorted(observed.items())]
    return calls, ids, fields, total, problem


def verify_native(files, load, subject, previous):
    for role, tree in (("original", ORIGINAL), ("borrowed", BORROWED), ("fields", TRIAL)):
        base = f"native/{role}/"
        build, receipt = load(base + "build.json"), load(base + "result.json")
        assert build["subject"] == receipt["subject"] and build["subject"]["tree"] == tree
        if role == "fields":
            assert receipt["subject"] == subject and build["build"]["exit"] == 0
        observed = files[base + "observed.jsonl"]
        assert receipt["run"]["exit"] == receipt["link"]["exit"] == 0
        assert receipt["library"] == build["library"] and receipt["run"]["log"] == binding(observed)
        fixture = load(base + "fixtures.json")
        assert receipt["inputs"] == binding(files[base + "fixtures.json"])
        frames = list(map(json.loads, observed.splitlines()))
        assert len(frames) == len(fixture["cases"]) == receipt["cases"] == 10
        out = {}
        for case, frame in zip(fixture["cases"], frames, strict=True):
            calls, ids, fields, value, problem = expected_trace(case)
            assert frame["case"] == case["name"] and frame["verifier_refusal"] is None
            assert frame["calls"] == calls
            record = frame["record"]
            assert record["format"] == "behavior.read_record.v1"
            [query] = record["facts"]["queries"]
            assert query["entity"] == "MoneyRow" and query["members"] == [{"id": key} for key in ids]
            actual = [[row["entity"], row["id"], row["field"], row["value"]]
                      for row in record["facts"].get("fields", [])]
            assert actual == fields
            if problem is None:
                assert record["result"] == "VALUE" and Fraction(record["value"]) == value
            else:
                assert record["result"] == "EVALUATION_ERROR" and "value" not in record
                [reason] = record["reasons"]
                assert reason["code"] == problem[0] and reason["message"].startswith(problem[1])
            replay = frame["replay"]
            if case["name"] == "provider_failure":
                assert replay == {
                    "matches": False,
                    "diff": ('reasons[0].message: record has "missing provider field a.default_value: '
                             'the evaluation needs this fact", replay has "no field fact for '
                             'MoneyRow a.default_value: the evaluation needs this fact"'),
                }
            else:
                assert replay == {"matches": True}
            out[case["name"]] = (calls, record, replay)
        assert out["mixed_members"] == out["mixed_members_reverse_provider"]
        assert observed == files["native/fields/observed.jsonl"]
    regression = load("fold-regression/result.json")
    assert regression["subject"] == subject and regression["link"]["exit"] == 0
    for label, count in (("regular", 18), ("lazy", 7)):
        native = regression["reports"][label]
        before = previous["files"][f"native/borrowed/{label}/observed.jsonl"]
        assert native["cases"] == count and native["run"]["exit"] == 0
        assert native["expected"] == native["run"]["log"] == before == binding(files[f"fold-regression/{label}.jsonl"])
        assert native["fixture"] == previous["files"][f"native/borrowed/{label}/fixtures.json"]
    test = load("tests/result.json")
    log = files["tests/tests.log"]
    assert test["subject"] == subject and test["run"]["exit"] == 0 and test["run"]["log"] == binding(log)
    passed = re.findall(rb"test result: ok\. (\d+) passed; 0 failed", log)
    assert len(passed) == 8 and sum(map(int, passed)) == 76


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    prior = load("previous/archive-index.json")
    subject = verify_source(files, load, prior)
    verify_proofs(files, load)
    verify_native(files, load, subject, prior)
    print("Verified seven fresh proof roots, ten exact traced read records, 25 preserved fold records and 76 native tests.")
