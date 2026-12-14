"""Verify the public ordered Sum behavior and exact extraction diagnostics, proof roots and exact native bounds."""

import hashlib
import io
import json
from fractions import Fraction
from pathlib import Path, PurePosixPath
import tarfile
from textwrap import dedent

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
    assert index["format"] == "core038.fold-order687.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage687.tar.xz.part{position:02d}"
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
TRIAL = "0fcaefd3685fa1abd407b11c015e686f2414ab17"
READER = "44fc3cbe6e3c4033f5867f5f7ae49b6200914fed"


def verify_source(files, load):
    preceding = load("previous/archive-index.json")
    assert preceding["format"] == "core038.exact-runtime686.v1"
    assert load("previous/remote-readback.json")["commit"] == "17e2c3a3f2cf5e61a65e24a94a40e52a5674a39d"
    baseline, candidate = load("trial/baseline.json"), load("trial/subject.json")
    reader = load("reader2/subject.json")
    assert baseline["tree"] == MATCH and candidate["tree"] == TRIAL and candidate["baseline_tree"] == MATCH
    assert reader["tree"] == READER and reader["baseline_tree"] == TRIAL
    for folder, label, subject, stage_error, root, source_role in (
        ("fold-capture", "EvaluatorFold687", baseline, b"Dynamic trait types are not supported yet", "crate::eval::_::fold", "original"),
        ("sum-capture", "OrderedSum687", candidate, b"Could not translate the function signature", "crate::eval::sum_members", "trial"),
        ("sum-reader2-capture", "OrderedReader2Sum687", reader, b"Could not match the contexts",
         "crate::eval::sum_members", "reader2"),
    ):
        location = f"capture/{folder}/"
        scope = load(location + "scope-with-format.json")
        result = load(location + "result-with-format.json")
        ir = load(location + label + "-receipt.json")
        emit = load(location + "Direct" + label + "-receipt.json")
        assert scope["trial"] == result["trial"] == subject and root in scope["start_from"]
        assert ir["input_tree"] == subject["tree"] and ir["intermediate"] == result["ir"] and ir["exit"] == 0
        assert emit["exit"] == result["exit"] == 2 and result["products"] == {}
        message = files[location + "Direct" + label + ".stdout"]
        assert stage_error in message
        raw = files[f"source/{source_role}-eval.rs"]
        assert scope["exact_sources"]["crates/behavior-core/src/eval.rs"] == {"blob": blob(raw), "binding": binding(raw)}
    owner = files["source/original-eval.rs"].decode()
    before, remainder = owner.split("            FoldOp::Sum => {\n", 1)
    branch, following = remainder.split("            FoldOp::Min | FoldOp::Max => {\n", 1)
    assert branch.endswith("            }\n")
    model = dedent(branch.removesuffix("            }\n")).replace("let v = per(self, id)?;", "let v = read_member(id)?;")
    trial = files["source/trial-eval.rs"].decode()
    beginning, helper = trial.split("fn sum_members<'a>(\n", 1)
    arguments, helper_body = helper.split(") -> Result<Value, String> {\n", 1)
    body, rest = helper_body.split("}\n\nfn num_err", 1)
    assert "mut read_member: impl FnMut(&'a String)" in arguments
    assert dedent(body) == model
    reconstructed = beginning + "fn num_err" + rest
    assert reconstructed == (
        before + "            FoldOp::Sum => sum_members(members, ty, body, |id| per(self, id)),\n"
        + "            FoldOp::Min | FoldOp::Max => {\n" + following
    )
    adapted = files["source/reader2-eval.rs"].decode()
    reader_before, methods = adapted.split("trait SumMemberReader {\n", 1)
    adapter, changed = methods.split("fn sum_members(\n", 1)
    _, body_and_rest = changed.split(") -> Result<Value, String> {\n", 1)
    assert "fn read_member(&mut self, id: &str)" in adapter
    assert reader_before.replace("|id: &str| per(self, id)", "|id| per(self, id)") == beginning
    assert body_and_rest.replace("let v = reader.read_member(id)?;", "let v = read_member(id)?;") == helper_body
    return baseline, candidate, reader


def mathematical_result(case):
    universe = case["request"]["facts"]["universe"][0]
    rows = {row["id"]: row for row in universe["members"] if row["active"]}
    typ, bounds, range_limit = {
        "DecimalRow": ({"t": "exact"}, [304, 94, 28, 76], lambda _: True),
        "MoneyRow": ({"t": "nominal", "name": "Money"}, [192, 7, 2, 48], lambda n: abs(n) < 10**26),
        "IntRow": ({"t": "int"}, [64, 1, 0, 19], lambda n: -2**63 <= n < 2**63),
    }[universe["entity"]]
    total, fields, accepted = Fraction(0), [], True
    for key in sorted(rows):
        row = rows[key]
        fields.append([key, "amount", row["amount"]])
        term = row["amount"]
        if term is None:
            term = row["default_value"]
            fields.append([key, "default_value", term])
        total += Fraction(term)
        if not range_limit(total):
            accepted = False
            break
    return {"value": str(total) if accepted else None, "failure": None if accepted else "numeric overflow",
            "visited": fields, "members": sorted(rows), "entity": universe["entity"], "type": typ, "bounds": bounds}


def verify_native(files, load, subjects):
    for role, tree in (("original", ORIGINAL), ("match", MATCH), ("trial", TRIAL), ("reader2", READER)):
        base = f"native/{role}/"
        result = load(base + "result.json")
        build = load(base + "build.json")
        assert result["subject"] == build["subject"] and build["subject"]["tree"] == tree
        if role != "original":
            assert result["subject"] == subjects[{"match": 0, "trial": 1, "reader2": 2}[role]]
        frames = files[base + "observed.jsonl"]
        assert result["run"]["exit"] == result["link"]["exit"] == 0
        assert result["library"] == build["library"] and result["run"]["log"] == binding(frames)
        assert result["inputs"] == binding(files[base + "fixtures.json"])
        observed = list(map(json.loads, frames.splitlines()))
        fixture = load(base + "fixtures.json")
        expected = {case["name"]: mathematical_result(case) for case in fixture["cases"]}
        assert len(observed) == result["cases"] == len(expected) == 18
        assert expected == load(base + "expected.json")
        assert [row["case"] for row in observed] == list(expected)
        for row in observed:
            ref, record = expected[row["case"]], row["record"]
            assert row["diagnostic"] is None and row["type"] == ref["type"] and row["bounds"] == ref["bounds"]
            if ref["failure"]:
                assert record["result"] == "EVALUATION_ERROR" and "value" not in record
                assert record["reasons"] == [{
                    "code": "EVALUATION_ERROR", "loc": {"file": "sum-order.ir", "line": 1},
                    "message": ref["failure"] + " in $c.amount.value_or($c.default_value)",
                }]
            else:
                assert record["result"] == "VALUE" and Fraction(record["value"]) == Fraction(ref["value"])
            [query] = record["facts"]["queries"]
            assert query["entity"] == ref["entity"]
            assert query["members"] == [{"id": key} for key in ref["members"]]
            fields = record["facts"].get("fields", [])
            assert [(field["id"], field["field"]) for field in fields] == [
                (key, name) for key, name, _ in ref["visited"]
            ]
            for field, (_, _, claimed) in zip(fields, ref["visited"], strict=True):
                assert field["entity"] == ref["entity"]
                actual = field["value"]
                assert (None if actual is None else Fraction(actual)) == (None if claimed is None else Fraction(claimed))
        records = {row["case"]: row["record"] for row in observed}
        for name in ("fixed_early_refusal", "decimal_mixed_filtered"):
            assert records[name] == records[name + "_reverse_transport"]
        assert Fraction(records["exact_decimal_magnitude"]["value"]) == 10**28
        assert records["fixed_early_refusal"]["result"] == "EVALUATION_ERROR"
        assert records["fixed_order_preserves_range"]["result"] == "VALUE"
        assert frames == files["native/match/observed.jsonl"]


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    subject = verify_source(files, load)
    verify_native(files, load, subject)
    print("Verified 18 exact ordered Sum records on four Rust trees and the exact translation diagnostics.")
