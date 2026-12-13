"""Verify the independently published source, proof receipts and comparisons."""

from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile

FORMAT = "core038.ordered-declaration-admission523.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage523.tar.xz.part{slot:02d}"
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


OWNERS = {
    b"admit.typecheck.declared_type_mismatch_hint": b"DirectDeclarationGenerated.hint",
    b"admit.typecheck.declared_type_mismatch_message": b"DirectDeclarationGenerated.mismatch",
    b"admit.typecheck.Ctx.require_boolean": b"DirectDeclarationGenerated.requireBoolean",
    b"admit.typecheck.derived_item": b"DirectDeclarationGenerated.derivedItem",
    b"admit.typecheck.ordered_derived_items_loop0.body": b"DirectDeclarationGenerated.collectBody",
    b"admit.typecheck.ordered_derived_items_loop0": b"DirectDeclarationGenerated.collectLoop",
    b"admit.typecheck.ordered_derived_items_loop1.body": b"DirectDeclarationGenerated.checkBody",
    b"admit.typecheck.ordered_derived_items_loop1": b"DirectDeclarationGenerated.checkLoop",
    b"admit.typecheck.ordered_derived_items": b"DirectDeclarationGenerated.orderedItems",
}
EXPR = b"admit.typecheck.Ctx.expr"
USERS = {
    b"admit.typecheck.derived_item",
    b"admit.typecheck.ordered_derived_items_loop1.body",
    b"admit.typecheck.ordered_derived_items_loop1",
    b"admit.typecheck.ordered_derived_items",
}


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
    assert trial["base_tree"] == "1a2a8ea2f999122126bff57ce4bef7f111bbe7e2"
    assert trial["path"] == "crates/behavior-core/src/admit/typecheck.rs" and trial["source"] == binding(source)
    assert trial["blob"] == hashlib.sha1(f"blob {len(source)}\0".encode() + source).hexdigest()
    rule = b"    fn require_boolean("
    registry = b"fn ordered_derived_items("
    hints = b"fn declared_type_mismatch_hint("
    item = b"pub(crate) fn derived_item("
    annotation = b"        if declared != body.ty {"
    next_branch = b"            return None;"
    old_pre, remainder = prior.split(rule)
    old_rule, remainder = remainder.split(registry)
    old_mid, remainder = remainder.split(hints)
    old_hints, remainder = remainder.split(item)
    old_product, remainder = remainder.split(annotation)
    old_report, old_post = remainder.split(next_branch, 1)
    new_pre, remainder = source.split(rule)
    new_rule, remainder = remainder.split(registry)
    new_mid, remainder = remainder.split(hints)
    new_hints, remainder = remainder.split(item)
    new_product, remainder = remainder.split(annotation)
    new_report, new_post = remainder.split(next_branch, 1)
    assert (old_pre, old_mid, old_product, old_post) == (new_pre, new_mid, new_product, new_post)
    assert all(b"format!(" in prior_part and b"format!(" not in changed
             for prior_part, changed in ((old_rule, new_rule), (old_hints, new_hints), (old_report, new_report)))

    acquisition = read("source/DeclarationReporting523-receipt.json")
    translation = read("source/DirectDeclarations523-receipt.json")
    scope = read("source/scope.json")
    extracted = read("source/result.json")
    emitted = files["source/emitted/Funs.lean"]
    externals = files["source/emitted/FunsExternal_Template.lean"]
    assert scope["start_from"] == ["crate::admit::typecheck::ordered_derived_items"]
    assert acquisition["exit"] == translation["exit"] == extracted["exit"] == 0
    assert acquisition["input_tree"] == trial["tree"] and extracted["trial"] == trial == scope["trial"]
    assert acquisition["intermediate"] == extracted["ir"]
    assert binding(emitted) == extracted["products"]["Funs.lean"]
    assert binding(externals) == extracted["products"]["FunsExternal_Template.lean"]
    for name in ("DeclarationReporting523", "DirectDeclarations523"):
        receipt = read(f"source/{name}-receipt.json")
        assert all(binding(files[f"source/{name}.{stream}"]) == receipt[stream] for stream in ("stdout", "stderr"))

    mounted = files["lean/project/DirectDeclarationGenerated.lean"]
    bound = read("lean/declaration-source-binding.json")
    assert bound["emitted"] == binding(emitted) and bound["module"] == binding(mounted)
    assert bound["functions"].keys() == {name.decode() for name in OWNERS}
    assert len(bound["unchanged"]) == 14
    for key, pin in bound["unchanged"].items():
        symbol = key.encode()
        base = files["source/parameter-emitted/Funs.lean" if symbol in PARAMETERS else "source/prior-emitted/Funs.lean"]
        candidate = definition(emitted, symbol)
        assert pin == binding(candidate) and tokens(candidate) == tokens(definition(base, symbol))
    expression, = re.findall(rb"^axiom " + re.escape(EXPR) + rb"\s*:\s+([\s\S]*?)(?=\n\n)", externals, re.MULTILINE)
    assert binding(expression) == bound["expression_signature"]
    assert b"abbrev DirectDeclarationGenerated.Expression :=\n  " + expression in mounted
    mapping = OWNERS | PARAMETERS | {EXPR: b"checkExpression"}
    for owner in USERS:
        mapping[owner] += b" checkExpression"
    rename = re.compile(b"|".join(re.escape(key) + rb"(?![\w.])" for key in mapping))
    for owner in OWNERS:
        raw = definition(emitted, owner)
        assert bound["functions"][owner.decode()] == binding(raw)
        checked = rename.sub(lambda match: mapping[match[0]], raw)
        if owner in USERS:
            checked = checked.replace(b"def " + mapping[owner],
                b"def " + OWNERS[owner] + b" (checkExpression : DirectDeclarationGenerated.Expression)", 1)
        assert checked in mounted and b"alloc.fmt.format" not in checked

    for name, label in read("lean/module-receipts.json").items():
        receipt = read(f"lean/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"lean/project/{name}.lean"])
        assert receipt["log"] == binding(files[f"lean/logs/{label}.log"])
    controls = read("lean/control-binding.json")
    actual, = re.findall(rb"^def DirectDeclarationGenerated.mismatch\n[\s\S]*?(?=\n\ndef )", mounted, re.MULTILINE)
    variants = {
        "ReboundOriginalDeclaration": actual,
        "ReboundMissingHint": actual.replace(b"deref hint\n", b'deref ""\n'),
        "ReboundSwappedTypes": actual.replace(b"CoreFmtDisplay declared", b"CoreFmtDisplay exchanged")
            .replace(b"CoreFmtDisplay actual", b"CoreFmtDisplay declared")
            .replace(b"CoreFmtDisplay exchanged", b"CoreFmtDisplay actual"),
    }
    assert controls.keys() == variants.keys()
    for name, function in variants.items():
        check = controls[name]
        data = files[f"lean/project/{name}.lean"]
        receipt = read(f"lean/logs/{name}.json")
        assert binding(data) == check["source"] == receipt["source"]
        assert binding(function) == check["definition"]
        assert function.replace(b"DirectDeclarationGenerated.mismatch", b"reboundDiagnostic") in data
        assert receipt["exit"] == check["expected"] == int(function != actual)
        log = files[f"lean/logs/{name}.log"]
        assert binding(log) == receipt["log"]
        if function != actual:
            assert b"could not unify the conclusion of `finalBorrowed ops.strings`" in log
    for suffix, code, message in (("fresh-kernel", 0, b"Fresh default kernel accepted 7 roots"),
            ("substituted-proof", 1, b"declaration type mismatch, 'DirectRegistryComposition.exactOrderedRegistry'")):
        label = f"lean/logs/direct-declarations-replay-{suffix}"
        log = files[label + ".log"]
        receipt = read(label + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and message in log

    qualification = read("native/candidate-qualification.json")
    assert qualification["source"] == trial
    assert all(qualification[key]["exit"] == 0 for key in ("build", "link", "tests"))
    expected_sizes = {"parameters": 40, "wire-types": 68, "cyclic": 1118, "general": 202, "declared-item": 28, "call-bindings": 42}
    assert {key: value["cases"] for key, value in qualification["observations"].items()} == expected_sizes
    for group in ("parameters", "wire-types", "declared-item", "call-bindings"):
        expected = read(f"native/{group}-expected.json")
        old = read(f"native/{group}-comparison.json")
        observed_results = qualification["observations"][group]
        results = files[f"native/{group}-release.jsonl"]
        assert observed_results["inputs"] == binding(files[f"native/{group}-corpus.json"])
        assert observed_results["results"]["exit"] == 0 and observed_results["results"]["log"] == binding(results) == old["outcomes"]
        observed = set()
        for row in map(json.loads, results.splitlines()):
            key = row["path"]
            assert key not in observed
            observed.add(key)
            for method in ("text_admission", "wire_admission"):
                value = json.loads(row[method]["report"])
                assert value["errors"] == expected[key] and value["ok"] == (not expected[key])
        assert observed == expected.keys() and len(observed) == expected_sizes[group]
    cyclic = qualification["observations"]["cyclic"]["results"]
    assert cyclic["exit"] == 0 and cyclic["log"] == read("native/prior-cycle-comparison.json")["outcomes"]
    general = qualification["observations"]["general"]["results"]
    assert general["exit"] == 0 and general["log"] == read("native/prior-qualification.json")["observations"]["general"]["results"]["log"]
    native_log = files["native/candidate-tests.log"]
    assert binding(native_log) == qualification["tests"]["log"]
    assert sorted(map(int, re.findall(rb"test result: ok\. (\d+) passed; 0 failed", native_log))) == [3, 4, 5, 5, 5, 9]
    return len(files)


if __name__ == "__main__":
    print(f"Verified {verify(Path(__file__).absolute().parent)} archive entries, seven proof roots and 1,498 public comparisons.")
