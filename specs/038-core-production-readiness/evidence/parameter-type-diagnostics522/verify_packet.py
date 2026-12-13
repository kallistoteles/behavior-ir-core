"""Verify the independently published source, proof receipts and comparisons."""

from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile

FORMAT = "core038.parameter-type-diagnostics522.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage522.tar.xz.part{slot:02d}"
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




TRANSLATED = {
    b"admit.resolve.named_diagnostic": b"DirectParameterGenerated.namedDiagnostic",
    b"admit.resolve.resolve_type": b"DirectParameterGenerated.resolveType",
    b"admit.resolve.params_loop.body": b"DirectParameterGenerated.parametersBody",
    b"admit.resolve.params_loop": b"DirectParameterGenerated.parametersLoop",
    b"admit.resolve.params": b"DirectParameterGenerated.parameters",
}


def definition(text, symbol):
    body, = re.findall(rb"^def " + re.escape(symbol) + rb"(?=[ \n])[\s\S]*?(?=\n\n(?:/--|end behavior_core))", text, re.MULTILINE)
    return body


def verify(folder):
    files = load_bytes(folder)

    def read(path):
        return json.loads(files[path])

    trial = read("source/trial.json")
    source = files["source/resolve.rs"]
    prior = files["source/prior-resolve.rs"]
    assert trial["base_tree"] == "6580a2f66afa8531d7e629046826531ab54c6ab3"
    assert trial["path"] == "crates/behavior-core/src/admit/resolve.rs" and trial["source"] == binding(source)
    assert trial["blob"] == hashlib.sha1(f"blob {len(source)}\0".encode() + source).hexdigest()
    wire = b"/// Resolves a wire type against the declarations."
    suffix = b"fn validate_public_item_name("
    params = b"pub(crate) fn params("
    before, remainder = source.split(wire)
    _, remainder = remainder.split(suffix)
    unchanged_between, params_body = remainder.split(params)
    prior_before, prior_rem = prior.split(wire)
    _, prior_rem = prior_rem.split(suffix)
    prior_between, _ = prior_rem.split(params)
    assert before.startswith(prior_before) and b"fn named_diagnostic" in before[len(prior_before):]
    assert unchanged_between == prior_between and b"format!(" not in params_body
    assert source.count(b"named_diagnostic(") == 12
    acquisition = read("source/ParameterReporting522-receipt.json")
    translation = read("source/DirectParameters522-receipt.json")
    emitted = files["source/emitted/Funs.lean"]
    extracted = read("source/result.json")
    assert acquisition["exit"] == translation["exit"] == extracted["exit"] == 0
    assert acquisition["input_tree"] == trial["tree"] and extracted["trial"] == trial
    assert acquisition["intermediate"] == extracted["ir"] and binding(emitted) == extracted["products"]["Funs.lean"]
    raw_base = files["source/prior-emitted/Funs.lean"]
    mounted = files["lean/project/DirectParameterGenerated.lean"]
    bound = read("lean/parameter-source-binding.json")
    assert bound["emitted"] == binding(emitted) and bound["module"] == binding(mounted)
    assert bound["functions"].keys() == {name.decode() for name in TRANSLATED}
    for key, pin in bound["unchanged"].items():
        assert pin == binding(definition(emitted, key.encode())) == binding(definition(raw_base, key.encode()))
    assert len(bound["unchanged"]) == 13
    renaming = re.compile(b"|".join(re.escape(key) + rb"(?![A-Za-z0-9._])" for key in TRANSLATED))
    for name in TRANSLATED:
        raw = definition(emitted, name)
        checked = renaming.sub(lambda match: TRANSLATED[match[0]], raw)
        assert checked in mounted and bound["functions"][name.decode()] == binding(raw)
        assert b"core.fmt.rt.Argument.new_display" not in checked and b"alloc.fmt.format" not in checked

    for name, label in read("lean/module-receipts.json").items():
        receipt = read(f"lean/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"lean/project/{name}.lean"])
        assert receipt["log"] == binding(files[f"lean/logs/{label}.log"])
    controls = read("lean/control-binding.json")
    before, = re.findall(rb"^def DirectParameterGenerated.namedDiagnostic\n[\s\S]*?(?=\n\ndef )", mounted, re.MULTILINE)
    assert controls["source"] == binding(before)
    original = before.replace(b"DirectParameterGenerated.namedDiagnostic", b"reboundNamedDiagnostic")
    positive = files["lean/project/ReboundOriginalNamedText.lean"]
    assert positive.count(original) == 1
    variants = {
        "ReboundSubstitutesSuffixForName": ("push_str message «name»".encode(), "push_str message (if False then «name» else after)".encode()),
        "ReboundDropsSuffix": (b"alloc.string.String.push_str message1 after",
            b"if False then alloc.string.String.push_str message1 after else ok message1"),
    }
    assert controls["variants"].keys() == {"ReboundOriginalNamedText", *variants}
    for name, control in controls["variants"].items():
        label = f"lean/logs/parameter-control-{name}"
        receipt = read(label + ".json")
        log = files[label + ".log"]
        data = files[f"lean/project/{name}.lean"]
        assert receipt["exit"] == control["expected_exit"] == int(name in variants)
        assert binding(data) == receipt["source"] == control["source"] and binding(log) == receipt["log"]
        if name in variants:
            old, new = variants[name]
            assert original.count(old) == 1 and data == positive.replace(original, original.replace(old, new))
            assert b"error: unsolved goals" in log and b"unknownIdentifier" not in log and b"nameText" in log
    for suffix, code, message in (("fresh-kernel", 0, b"Fresh default kernel accepted 8 roots"),
            ("substituted-proof", 1, b"declaration type mismatch, 'DirectTypeParameterComposition.exactParameters'")):
        label = f"lean/logs/direct-parameters-replay-{suffix}"
        log = files[label + ".log"]
        receipt = read(label + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and message in log

    qualification = read("native/candidate-qualification.json")
    assert qualification["source"] == trial
    assert all(qualification[key]["exit"] == 0 for key in ("build", "link", "tests"))
    expected_sizes = {"parameters": 40, "wire-types": 68, "cyclic": 1118, "general": 202}
    assert {key: value["cases"] for key, value in qualification["observations"].items()} == expected_sizes
    for group in ("parameters", "wire-types"):
        expected = read(f"native/{group}-expected.json")
        old = read(f"native/{group}-comparison.json")
        cargo = qualification["observations"][group]
        results = files[f"native/{group}-release.jsonl"]
        assert cargo["results"]["exit"] == 0 and cargo["results"]["log"] == binding(results) == old["outcomes"]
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

    direct = read("native/direct-text-receipt.json")
    start = source.index(b"fn named_diagnostic(")
    end = source.index(b"\n}\n", start) + len(b"\n}\n")
    helper = files["native/exact_named_diagnostic.rs"]
    assert helper.startswith(source[start:end]) and direct["fixture"] == binding(helper) and direct["trial"] == trial["tree"]
    actual = files["native/direct-text.jsonl"]
    assert direct["link"]["exit"] == direct["results"]["exit"] == 0 and direct["results"]["log"] == binding(actual)
    rows = [json.loads(row) for row in actual.splitlines()]
    assert len(rows) == len({tuple(row[:3]) for row in rows}) == direct["cases"] == 512
    assert all("".join(row[:3]) == row[3] for row in rows)
    return len(files)


if __name__ == "__main__":
    print(f"Verified {verify(Path(__file__).absolute().parent)} archive entries, eight proof roots and 1,428 public comparisons.")
