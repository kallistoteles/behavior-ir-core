"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile

FORMAT = "core038.ordinary-operator-registry526.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage526.tar.xz.part{slot:02d}"
        piece = (folder / item["name"]).read_bytes()
        assert 0 < len(piece) <= 45000 and binding(piece) == item["binding"]
        pieces.append(piece)
    archive = b"".join(pieces)
    assert binding(archive) == index["archive"] and len(archive) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as tar:
        for member in tar:
            path = Path(member.name)
            assert not path.is_absolute() and ".." not in path.parts and not DENIED.intersection(path.parts)
            assert member.isfile() and member.name not in files and member.size <= 16 * 1024**2
            files[member.name] = data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files




PARAMETERS = {
    b"admit.resolve.named_diagnostic": b"DirectParameterGenerated.namedDiagnostic",
    b"admit.resolve.resolve_type": b"DirectParameterGenerated.resolveType",
    b"admit.resolve.params_loop.body": b"DirectParameterGenerated.parametersBody",
    b"admit.resolve.params_loop": b"DirectParameterGenerated.parametersLoop",
    b"admit.resolve.params": b"DirectParameterGenerated.parameters",
}


MUTUAL = {
    "admit.typecheck.Ctx.expr": "DirectOperatorGenerated.expression",
    "admit.typecheck.Ctx.non_operator": "DirectOperatorGenerated.nonOperator",
    "admit.typecheck.Ctx.operator": "DirectOperatorGenerated.operator",
    "admit.typecheck.Ctx.check_and_finish_operator": "DirectOperatorGenerated.checkAndFinish",
    "admit.typecheck.Ctx.check_and_finish_operator_loop.body": "DirectOperatorGenerated.argumentsBody",
    "admit.typecheck.Ctx.check_and_finish_operator_loop": "DirectOperatorGenerated.argumentsLoop",
}
EXTERNAL = {
    "admit.typecheck.Ctx.fold": "fold",
    "admit.typecheck.Ctx.enum_map": "enumMap",
    "admit.typecheck.Ctx.literal": "literal",
    "admit.typecheck.universe_use": "universeUse",
    "admit.typecheck.decode_membership": "membership",
}
SHARED = {
    "admit.typecheck.Ctx.diagnostic_text": "DirectExpressionGenerated.diagnosticText",
    "admit.typecheck.Ctx.resolve_type": "DirectExpressionGenerated.resolveType",
    "admit.typecheck.Ctx.derived_arity_message": "DirectCallGenerated.arityMessage",
    "admit.typecheck.Ctx.derived_argument_type_message": "DirectCallGenerated.argumentTypeMessage",
}
UNCHANGED = (
    "admit.typecheck.Ctx.finish_operator",
    "admit.typecheck.Ctx.diagnostic_operands", "admit.typecheck.Ctx.diagnostic_operands_loop.body",
    "admit.typecheck.Ctx.diagnostic_operands_loop", "admit.typecheck.Ctx.type_error",
    "admit.typecheck.Ctx.type_error_message", "admit.typecheck.Ctx.relational_allowed",
    "admit.typecheck.convert", "admit.typecheck.make_some", "admit.typecheck.make_to_decimal",
    "admit.typecheck.reference_operand", "admit.hash.expr",
    "admit.typecheck.op_label", "admit.AdmissionError.new", "semantic.types.TypeCode.as_str", "semantic.expr.Expr.new",
)


def definition(text, symbol):
    body, = re.findall(rb"^def\s+" + re.escape(symbol) + rb"(?=[ \n])[\s\S]*?(?=\n\n(?:/--|end behavior_core|mutual))",
        text, re.MULTILINE)
    return body


def tokens(code):
    return re.findall(r'"(?:[^"\\]|\\.)*"|[\w.$]+|[^\s]', code.decode())


def verify(folder):
    files = load_bytes(folder)

    def read(path):
        return json.loads(files[path])

    trial = read("source/trial.json")
    source = files["source/typecheck.rs"]
    prior = files["source/prior-typecheck.rs"]
    assert trial["base_tree"] == "345406c603fbb934174321d05faeea77e0bf370d"
    assert trial["path"] == "crates/behavior-core/src/admit/typecheck.rs" and trial["source"] == binding(source)
    assert trial["blob"] == hashlib.sha1(f"blob {len(source)}\0".encode() + source).hexdigest()
    split = source.index(b"        self.check_and_finish_operator(op, args, loc)")
    resume = source.index(b"        let mut typed = Vec::new();", split)
    assert source[:split] + source[resume:] == prior
    assert b"fn check_and_finish_operator(" in source[split:resume]

    acquisition = read("source/OperatorReporting526-receipt.json")
    translation = read("source/DirectOperators526-receipt.json")
    scope = read("source/scope.json")
    extracted = read("source/result.json")
    emitted = files["source/emitted/Funs.lean"]
    externals = files["source/emitted/FunsExternal_Template.lean"]
    assert scope["start_from"] == ["crate::admit::typecheck::_::expr"]
    assert acquisition["exit"] == translation["exit"] == extracted["exit"] == 0
    assert acquisition["input_tree"] == trial["tree"] and extracted["trial"] == trial == scope["trial"]
    assert acquisition["intermediate"] == extracted["ir"]
    assert binding(emitted) == extracted["products"]["Funs.lean"]
    assert binding(externals) == extracted["products"]["FunsExternal_Template.lean"]
    for name in ("OperatorReporting526", "DirectOperators526"):
        receipt = read(f"source/{name}-receipt.json")
        assert all(binding(files[f"source/{name}.{stream}"]) == receipt[stream] for stream in ("stdout", "stderr"))

    mounted = files["lean/project/DirectOperatorGenerated.lean"]
    bound = read("lean/operator-source-binding.json")
    assert bound["emitted"] == binding(emitted) and bound["module"] == binding(mounted)
    assert bound["external"] == binding(externals)
    assert bound["functions"].keys() == MUTUAL.keys()
    assert bound["type_source"] == binding(files["source/types.rs"]) == binding(files["source/prior-types.rs"])
    old = files["source/prior-emitted/Funs.lean"]
    finished = re.findall(rb"^def\s+(admit\.typecheck\.Ctx\.finish_operator_loop\d+(?:\.body)?)\b", old, re.MULTILINE)
    assert len(set(finished)) == len(finished) and len(finished) > 30
    expected_unchanged = set(UNCHANGED) | SHARED.keys() | {symbol.decode() for symbol in finished}
    assert bound["unchanged"].keys() == expected_unchanged
    for key, pin in bound["unchanged"].items():
        symbol = key.encode()
        base = files["source/call-emitted/Funs.lean"] if key in SHARED else old
        candidate = definition(emitted, symbol)
        assert pin == binding(candidate) and tokens(candidate) == tokens(definition(base, symbol))
    signatures = {}
    for symbol, field in (EXTERNAL | {"semantic.types.type_of_op": "typeOfOperator",
        "admit.typecheck.Ctx.query": "query"}).items():
        pattern = rb"^axiom " + re.escape(symbol.encode()) + rb"\s*:\s+([\s\S]*?)(?=\n\n)"
        raw, = re.findall(pattern, externals, re.MULTILINE)
        if field == "query":
            assert b"  query : " + raw in mounted
        else:
            prior_signature, = re.findall(pattern, files["source/call-emitted/FunsExternal_Template.lean"], re.MULTILINE)
            assert raw == prior_signature
        signatures[field] = raw
    assert b"variable (boundary : DirectOperatorGenerated.Boundary)" in mounted
    assert bound["boundary"] == {field: binding(signature) for field, signature in signatures.items()}
    mapping = {(k.encode()): v.encode() for k, v in (SHARED | MUTUAL).items()} | {
        k.encode(): ("boundary." + v).encode() for k, v in EXTERNAL.items()
    }
    mapping[b"admit.typecheck.Ctx.query"] = b"boundary.query"
    rename = re.compile(b"|".join(re.escape(key) + rb"(?![\w.])" for key in mapping))
    for owner in MUTUAL:
        symbol = owner.encode()
        raw, = re.findall(rb"^def " + re.escape(symbol) + rb"(?=[ \n])[\s\S]*?^partial_fixpoint$", emitted, re.MULTILINE)
        assert bound["functions"][owner] == binding(raw)
        assert rename.sub(lambda match: mapping[match[0]], raw) in mounted
    assert len(re.findall(rb"^def admit.typecheck.Ctx.operator_loop[0-9]+\.body", old, re.MULTILINE)) == 21
    assert len(re.findall(rb"^def admit.typecheck.Ctx.check_and_finish_operator_loop\.body", emitted, re.MULTILINE)) == 1

    for name, label in read("lean/module-receipts.json").items():
        receipt = read(f"lean/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"lean/project/{name}.lean"])
        assert receipt["log"] == binding(files[f"lean/logs/{label}.log"])
    controls = read("lean/control-binding.json")
    symbol = b"DirectOperatorGenerated.argumentsBody"
    actual, = re.findall(rb"^def " + re.escape(symbol) + rb"\n[\s\S]*?^partial_fixpoint$", mounted, re.MULTILINE)
    variants = {
        "ReboundOriginalArguments": actual,
        "ReboundDropsOperand": actual.replace(b"ok (typed2, failed)", b"ok (if False then typed2 else typed, failed)"),
        "ReboundForgetsFailure": actual.replace(b"none => ok (typed, true)", b"none => ok (typed, failed)"),
    }
    assert controls.keys() == variants.keys()
    for name, template in variants.items():
        check = controls[name]
        receipt_name = check["receipt"]
        assert receipt_name == name + "-checked"
        data = files[f"lean/project/{name}.lean"]
        receipt = read(f"lean/logs/{receipt_name}.json")
        log = files[f"lean/logs/{receipt_name}.log"]
        assert binding(data) == check["source"] == receipt["source"]
        assert binding(template) == check["definition"]
        rebound = template.removesuffix(b"\npartial_fixpoint").replace(b"def " + symbol,
            b"def reboundStep (boundary : DirectOperatorGenerated.Boundary)").replace(
            b"DirectOperatorGenerated.expression\n", b"DirectOperatorGenerated.expression boundary\n")
        assert rebound in data
        assert receipt["exit"] == check["expected"] == int(template != actual)
        assert binding(log) == receipt["log"]
        if template != actual:
            assert b"is not definitionally equal to target" in log
            assert b"Unknown identifier" not in log and b"Variable name" not in log
    for suffix, code, message in (("fresh-kernel", 0, b"Fresh default kernel accepted 9 roots"),
            ("substituted-proof", 1, b"declaration type mismatch, 'DirectOperatorRegistry.exactRegistry'")):
        label = f"lean/logs/direct-operators-replay-{suffix}"
        log = files[label + ".log"]
        receipt = read(label + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and message in log

    qualification = read("native/candidate-qualification.json")
    assert qualification["source"] == trial
    assert all(qualification[key]["exit"] == 0 for key in ("build", "link", "tests"))
    expected_sizes = {"parameters": 40, "wire-types": 68, "cyclic": 1118, "general": 202, "declared-item": 28, "call-bindings": 42, "leaf-expressions": 72, "fields": 20, "call-prefix": 72, "operator-trees": 56}
    assert {key: value["cases"] for key, value in qualification["observations"].items()} == expected_sizes
    policy = read("native/policy-qualification.json")
    assert policy["trial"] == trial and policy["binary"] == qualification["binary"]
    assert policy["queries"] == read("native/stage507-universe-comparison.json")
    assert policy["queries"]["cases"] == 168 and policy["reads"]["cases"] == 4
    assert policy["queries"]["counts"] == {"accepted": 88, "QUERY_NOT_ALLOWED": 64, "NON_LOCAL_PREDICATE": 16}
    assert policy["reads"]["counts"] == {"READ_CALL_NOT_ALLOWED": 2, "UNKNOWN_DERIVED": 2}
    for group in ("parameters", "wire-types", "declared-item", "call-bindings", "leaf-expressions", "fields", "call-prefix", "operator-trees",
                  "universe", "read-entry"):
        expected = read(f"native/{group}-expected.json")
        results = files["native/release-universe.jsonl" if group == "universe" else f"native/{group}-release.jsonl"]
        corpus = files[f"native/{group}-corpus.json"]
        if group in ("universe", "read-entry"):
            comparison = policy["queries" if group == "universe" else "reads"]
            assert comparison["corpus"] == binding(corpus)
            cases = comparison["cases"]
        else:
            comparison = read(f"native/{group}-qualification.json" if group == "fields" else f"native/{group}-comparison.json")
            actual = qualification["observations"][group]
            assert actual["inputs"] == binding(corpus)
            assert actual["results"]["exit"] == 0 and actual["results"]["log"] == binding(results)
            cases = expected_sizes[group]
        assert binding(results) == comparison["outcomes"]
        observed = set()
        for row in map(json.loads, results.splitlines()):
            key = row["path"]
            assert key not in observed
            observed.add(key)
            if isinstance(expected[key], dict):
                assert json.loads(row["text_admission"]["report"])["errors"] == expected[key]["text"]
                assert row["text_admission"]["module_debug"] is None
                assert row["wire_admission"] == expected[key]["wire"]
                continue
            for method in ("text_admission", "wire_admission"):
                value = json.loads(row[method]["report"])
                assert value["errors"] == expected[key] and value["ok"] == (not expected[key])
        assert observed == expected.keys() and len(observed) == cases
    cyclic = qualification["observations"]["cyclic"]["results"]
    assert cyclic["exit"] == 0 and cyclic["log"] == read("native/prior-cycle-comparison.json")["outcomes"]
    general = qualification["observations"]["general"]["results"]
    assert general["exit"] == 0 and general["log"] == read("native/prior-qualification.json")["observations"]["general"]["results"]["log"]
    native_log = files["native/candidate-tests.log"]
    assert binding(native_log) == qualification["tests"]["log"]
    assert sorted(map(int, re.findall(rb"test result: ok\. (\d+) passed; 0 failed", native_log))) == [3, 4, 5, 5, 5, 9]
    return len(files)


if __name__ == "__main__":
    print(f"Verified {verify(Path(__file__).absolute().parent)} archive entries, nine proof roots and 1,890 public comparisons.")
