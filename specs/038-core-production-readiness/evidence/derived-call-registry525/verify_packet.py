"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile

FORMAT = "core038.derived-call-registry525.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage525.tar.xz.part{slot:02d}"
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


CALL_HELPERS = {
    "admit.typecheck.Ctx.derived_arity_message": "DirectCallGenerated.arityMessage",
    "admit.typecheck.Ctx.derived_argument_type_message": "DirectCallGenerated.argumentTypeMessage",
}
HELPERS = {
    "admit.typecheck.Ctx.diagnostic_text": "DirectExpressionGenerated.diagnosticText",
    "admit.typecheck.Ctx.resolve_type": "DirectExpressionGenerated.resolveType",
}
MUTUAL = {
    "admit.typecheck.Ctx.expr": "DirectCallGenerated.expression",
    "admit.typecheck.Ctx.non_operator": "DirectCallGenerated.nonOperator",
}
EXTERNAL = {
    "admit.typecheck.Ctx.operator": "operator",
    "admit.typecheck.Ctx.fold": "fold",
    "admit.typecheck.Ctx.enum_map": "enumMap",
    "admit.typecheck.Ctx.literal": "literal",
    "admit.typecheck.universe_use": "universeUse",
    "admit.typecheck.decode_membership": "membership",
    "semantic.types.type_of_op": "typeOfOperator",
}
UNCHANGED = (
    "admit.typecheck.named_param_loop.body", "admit.typecheck.named_param_loop", "admit.typecheck.named_param",
    "admit.resolve.Decls.entity_names",
    "admit.typecheck.first_derived_argument_problem", "admit.typecheck.first_derived_argument_problem_loop.body",
    "admit.typecheck.first_derived_argument_problem_loop", "admit.typecheck.derived_argument_problem",
    "admit.typecheck.candidate_arguments_only", "admit.typecheck.candidate_arguments_only_loop.body",
    "admit.typecheck.candidate_arguments_only_loop", "admit.typecheck.is_candidate_at",
    "admit.typecheck.Ctx.param", "admit.typecheck.Ctx.err", "admit.typecheck.scalar_parameter_type",
    "admit.typecheck.declared_field_type", "semantic.module.EntityItem.field_type_loop.body",
    "semantic.module.EntityItem.field_type_loop", "semantic.module.EntityItem.field_type", "semantic.expr.Expr.new",
)


def definition(text, symbol):
    body, = re.findall(rb"^def " + re.escape(symbol) + rb"(?=[ \n])[\s\S]*?(?=\n\n(?:/--|end behavior_core))",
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
    assert trial["base_tree"] == "6fa65840316f217b152869f1c36802aaa56e63bd"
    assert trial["path"] == "crates/behavior-core/src/admit/typecheck.rs" and trial["source"] == binding(source)
    assert trial["blob"] == hashlib.sha1(f"blob {len(source)}\0".encode() + source).hexdigest()
    helpers = b"    fn derived_arity_message("
    opening = b"    fn non_operator("
    call = b"            WExprKind::Derived { name, args } => {"
    end = b"            WExprKind::Select { .. }"
    old_prefix, rest = prior.split(opening)
    old_before, rest = rest.split(call, 1)
    old_call, old_after = rest.split(end, 1)
    new_prefix, rest = source.split(helpers, 1)
    new_helpers, rest = rest.split(opening)
    new_before, rest = rest.split(call, 1)
    new_call, new_after = rest.split(end, 1)
    assert (old_prefix, old_before, old_after) == (new_prefix, new_before, new_after)
    assert old_call.count(b"format!(") == 7 and b"format!(" not in new_call and b"format!(" not in new_helpers

    acquisition = read("source/CallReporting525-receipt.json")
    translation = read("source/DirectCalls525-receipt.json")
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
    for name in ("CallReporting525", "DirectCalls525"):
        receipt = read(f"source/{name}-receipt.json")
        assert all(binding(files[f"source/{name}.{stream}"]) == receipt[stream] for stream in ("stdout", "stderr"))

    mounted = files["lean/project/DirectCallGenerated.lean"]
    bound = read("lean/call-source-binding.json")
    assert bound["emitted"] == binding(emitted) and bound["module"] == binding(mounted)
    assert bound["external"] == binding(externals)
    assert bound["functions"].keys() == CALL_HELPERS.keys() | MUTUAL.keys()
    expected_unchanged = set(UNCHANGED) | HELPERS.keys() | {"admit.resolve.named_diagnostic", "admit.resolve.resolve_type"}
    assert bound["unchanged"].keys() == expected_unchanged
    for key, pin in bound["unchanged"].items():
        symbol = key.encode()
        base_path = "source/prior-emitted/Funs.lean"
        if symbol in PARAMETERS:
            base_path = "source/parameter-emitted/Funs.lean"
        if key in HELPERS:
            base_path = "source/leaf-emitted/Funs.lean"
        candidate = definition(emitted, symbol)
        assert pin == binding(candidate) and tokens(candidate) == tokens(definition(files[base_path], symbol))
    signatures = {}
    for symbol, field in EXTERNAL.items():
        pattern = rb"^axiom " + re.escape(symbol.encode()) + rb"\s*:\s+([\s\S]*?)(?=\n\n)"
        raw, = re.findall(pattern, externals, re.MULTILINE)
        prior_signature, = re.findall(pattern, files["source/leaf-emitted/FunsExternal_Template.lean"], re.MULTILINE)
        assert raw == prior_signature
        signatures[field] = raw
    assert b"variable (boundary : DirectExpressionGenerated.Boundary)" in mounted
    assert bound["boundary"] == {field: binding(signature) for field, signature in signatures.items()}
    mapping = {(k.encode()): v.encode() for k, v in (HELPERS | CALL_HELPERS | MUTUAL).items()} | PARAMETERS | {
        k.encode(): ("boundary." + v).encode() for k, v in EXTERNAL.items()
    }
    rename = re.compile(b"|".join(re.escape(key) + rb"(?![\w.])" for key in mapping))
    for owner in CALL_HELPERS.keys() | MUTUAL.keys():
        symbol = owner.encode()
        if owner in MUTUAL:
            raw, = re.findall(rb"^def " + re.escape(symbol) + rb"(?=[ \n])[\s\S]*?^partial_fixpoint$", emitted, re.MULTILINE)
        else:
            raw = definition(emitted, symbol).removesuffix(b"\n\nmutual")
        assert bound["functions"][owner] == binding(raw)
        assert rename.sub(lambda match: mapping[match[0]], raw) in mounted
    start = mounted.index("  | wire.WExprKind.Derived «name» args =>".encode())
    end = mounted.index(b"\n  | wire.WExprKind.", start + 1)
    assert b"core.fmt.rt.Argument.new_display" not in mounted[start:end]

    for name, label in read("lean/module-receipts.json").items():
        receipt = read(f"lean/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"lean/project/{name}.lean"])
        assert receipt["log"] == binding(files[f"lean/logs/{label}.log"])
    controls = read("lean/control-binding.json")
    for family, member, old, changed in (
        ("Arity", b"arityMessage", b"String.push_str message s3", b"String.push_str message (if False then s3 else s1)"),
        ("ArgumentType", b"argumentTypeMessage", b"CoreFmtDisplay expected", b"CoreFmtDisplay (if False then expected else actual)"),
    ):
        symbol = b"DirectCallGenerated." + member
        actual, = re.findall(rb"^def " + re.escape(symbol) + rb"\n[\s\S]*?(?=\n\n(?:def|section))", mounted, re.MULTILINE)
        assert actual.count(old) == 1
        for variant, renderer, expected_exit in (("Original", actual, 0), ("Substituted", actual.replace(old, changed), 1)):
            name = "Rebound" + variant + family
            check = controls[name]
            receipt_name = check["receipt"]
            assert receipt_name == name + "-semantic"
            data = files[f"lean/project/{name}.lean"]
            receipt = read(f"lean/logs/{receipt_name}.json")
            log = files[f"lean/logs/{receipt_name}.log"]
            assert binding(data) == check["source"] == receipt["source"]
            assert binding(renderer) == check["definition"]
            assert renderer.replace(symbol, b"reboundMessage") in data
            assert receipt["exit"] == check["expected"] == expected_exit
            assert binding(log) == receipt["log"]
            if expected_exit:
                assert b"Variable name" not in log and b"unknownIdentifier" not in log
                assert any(marker in log for marker in (b"could not unify", b"unsolved goals", b"Application type mismatch"))
    for suffix, code, message in (("fresh-kernel", 0, b"Fresh default kernel accepted 9 roots"),
            ("substituted-proof", 1, b"declaration type mismatch, 'DirectCallRegistry.exactRegistry'")):
        label = f"lean/logs/direct-calls-replay-{suffix}"
        log = files[label + ".log"]
        receipt = read(label + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and message in log

    qualification = read("native/candidate-qualification.json")
    assert qualification["source"] == trial
    assert all(qualification[key]["exit"] == 0 for key in ("build", "link", "tests"))
    expected_sizes = {"parameters": 40, "wire-types": 68, "cyclic": 1118, "general": 202, "declared-item": 28, "call-bindings": 42, "leaf-expressions": 72, "fields": 20, "call-prefix": 72}
    assert {key: value["cases"] for key, value in qualification["observations"].items()} == expected_sizes
    policy = read("native/policy-qualification.json")
    assert policy["trial"] == trial and policy["binary"] == qualification["binary"]
    assert policy["queries"] == read("native/stage507-universe-comparison.json")
    assert policy["queries"]["cases"] == 168 and policy["reads"]["cases"] == 4
    assert policy["queries"]["counts"] == {"accepted": 88, "QUERY_NOT_ALLOWED": 64, "NON_LOCAL_PREDICATE": 16}
    assert policy["reads"]["counts"] == {"READ_CALL_NOT_ALLOWED": 2, "UNKNOWN_DERIVED": 2}
    for group in ("parameters", "wire-types", "declared-item", "call-bindings", "leaf-expressions", "fields", "call-prefix",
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
    print(f"Verified {verify(Path(__file__).absolute().parent)} archive entries, nine proof roots and 1,834 public comparisons.")
