"""Verify the exact Rust capture, proof-tool delta, Lean kernel, and quality records."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile

ROOT = Path(__file__).resolve().parent
TREE = "f991097c41674442399c5141b2b660d536ddb47b"
PACKAGE = "DirectLegacyModuleIdentity665"
CONTROL = "DirectCheckedControl665"
PRIOR = "DirectCheckedModuleIdentity664"
MODULES = ("TypesExternal", "Types", "FunsExternal", "Funs")
COUNTS = {
    "cargo fmt": (0, 0), "clippy": (0, 0), "cargo test": (1797, 29),
    "prepared state work": (15, 0), "incremental validation work": (55, 5),
    "cargo build": (0, 0), "determinism check": (0, 0), "boundary": (0, 0),
    "public surface": (0, 0), "external consumer": (143, 0), "workflows": (0, 0),
    "terms": (0, 0), "script tests": (0, 0),
}
ROOTS = {
    "LegacyModuleFraming.exactKindByte", "LegacyCountLaw.exactConversion", "LegacyCountLaw.clampsToMaximum",
    "LegacyCountLaw.exactCappedValue", "LegacyModuleFraming.exactCountBytes", "LegacyModuleFraming.exactReferenceBytes",
    *(f"LegacyModuleBytes.{name}" for name in ("entryUsesUtf8", "exactDefault", "exactText", "exactNextRow",
        "exactLoop", "exactEncodedRowCount", "exactLegacyPreimage")),
}


def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def read_archive():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.legacy-module-qualification666.v1"
    pieces = []
    for row in index["parts"]:
        assert re.fullmatch(r"stage666\.tar\.xz\.part\d\d", row["name"])
        piece = (ROOT / row["name"]).read_bytes()
        assert binding(piece) == row["binding"]
        pieces.append(piece)
    compressed = b"".join(pieces)
    assert binding(compressed) == index["archive"]
    content = {}
    with tarfile.open(fileobj=io.BytesIO(compressed), mode="r:xz") as archive:
        for member in archive:
            path = Path(member.name)
            assert member.isfile() and not path.is_absolute() and ".." not in path.parts
            assert not {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}.intersection(path.parts)
            assert member.name not in content and member.name in index["files"] and member.size <= 24 * 1024**2
            raw = archive.extractfile(member).read()
            assert binding(raw) == index["files"][member.name]
            content[member.name] = raw
    assert content.keys() == index["files"].keys()
    return content


def definition(text, keyword, symbol):
    [found] = re.findall(rf"^{keyword} {re.escape(symbol)}(?=\s)\s*.*?(?=\n\n)", text, re.M | re.S)
    return found


def acquisition(content):
    subject = json.loads(content["acquisition/subject.json"])
    assert subject["tree"] == TREE
    scope = json.loads(content["acquisition/scope-legacy-identity.json"])
    capture = json.loads(content["acquisition/LegacyModuleIdentity664-receipt.json"])
    diagnostic = json.loads(content["acquisition/result-legacy-identity.json"])
    assert diagnostic["exit"] == 2 and b"item 'len'" in content["acquisition/DirectLegacyModuleIdentity664.stdout"]
    assert capture["exit"] == 0 and capture["input_tree"] == TREE
    assert scope["trial"] == diagnostic["trial"] == subject
    ir = content[f"emitter/{PACKAGE}.llbc"]
    assert binding(ir) == capture["intermediate"] == diagnostic["ir"]
    translation = json.loads(ir)["translated"]
    options = translation["options"]
    assert scope["start_from"] == options["start_from"] == ["crate::admit::hash::module"]
    assert scope["opaque"] == options["opaque"] == ["crate::admit::hash::sha256_chunks"]
    assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for name, receipt in scope["exact_sources"].items():
        raw = content["acquisition/source/" + name]
        assert receipt == {"blob": blob(raw), "binding": binding(raw)}
        [file] = [row for row in translation["files"]
                  if row and row["crate_name"] == "behavior_core" and row["name"].get("Local") == name]
        assert file["contents"].encode() == raw
    return subject, binding(ir)


def check_emitter(content, subject, ir):
    raw = lambda name: content["emitter/" + name]
    admitted = json.loads(raw("admission.json"))
    compiler = json.loads(raw("result.json"))
    cold = json.loads(raw("emitter-build.json"))
    resumed = json.loads(raw("emitter-resumed.json"))
    assert compiler["initial"] == cold and compiler["build"] == resumed
    assert cold["exit"] != 0 and cold["stop"] == "wall limit" and cold["log"] == binding(raw("emitter-build.log"))
    assert resumed["exit"] == 0 and resumed["stop"] is None and resumed["log"] == binding(raw("emitter-resumed.log"))
    before = b'"core.iter.traits.exact_size.ExactSizeIterator" ~parent_clauses:["iteratorInst"];'
    after = b'"LegacyExactSizeIterator" ~parent_clauses:["iteratorInst"] ~methods:[("len", "len")];'
    registry = raw("registry-before.ml")
    assert registry.count(before) == 1 and raw("registry-after.ml") == registry.replace(before, after)
    assert admitted["registry"] == binding(raw("registry-after.ml"))
    assert admitted["inputs"]["aeneas/extract/ExtractBuiltinLean.ml"] == binding(registry)
    result = json.loads(raw("legacy-translation.json"))
    control = json.loads(raw("checked-emitter-control.json"))
    assert result["trial"] == subject and result["input"] == ir and result["exit"] == 0
    assert result["compiler"] == control["compiler"] == compiler["compiler"] != admitted["base_emitter"]
    checked = json.loads(content["acquisition/result.json"])
    assert checked["exit"] == 0 and checked["trial"] == subject and checked["ir"] == control["input"] == binding(raw(f"{CONTROL}.llbc"))
    for name in (PACKAGE, CONTROL):
        receipt = json.loads(raw(name + "-receipt.json"))
        assert receipt["exit"] == 0
        for stream in ("stdout", "stderr"):
            assert receipt[stream] == binding(raw(f"{name}.{stream}"))
    for path, digest in result["products"].items():
        assert binding(raw("generated/" + path)) == digest
    for name, compared in control["products"].items():
        original, emitted = content["acquisition/generated/" + name], raw("checked-control/" + name)
        assert compared == {"before": binding(original), "after": binding(emitted)}
        assert original == emitted.replace(CONTROL.encode(), PRIOR.encode())


def proof(content, subject, ir):
    raw = lambda name: content["proof/" + name]
    mount = json.loads(raw("legacy-module-mount.json"))
    result = json.loads(content["emitter/legacy-translation.json"])
    assert mount["tree"] == subject["tree"] and mount["input"] == ir and mount["emitter"] == result["compiler"]
    model = raw("project/LegacyExactSizeIteratorModel.lean")
    assert binding(model) == mount["iterator_model"]
    assert b"iteratorInst : core.iter.traits.iterator.Iterator Self Item" in model
    assert b"len : Self \xe2\x86\x92 Result Usize" in model
    compiled = {"LegacyExactSizeIteratorModel": "LegacyExactSizeIteratorModel", "LegacyModuleFraming": "LegacyModuleFraming",
        "legacy-count-law-maximum": "LegacyCountLaw", "legacy-module-bytes-complete": "LegacyModuleBytes",
        "legacy-module-byte-checks-final": "LegacyModuleByteChecks"}
    declared = set()
    for name in MODULES:
        input_name = f"{name}{'_Template' if name.endswith('External') else ''}.lean"
        original = content[f"emitter/generated/{input_name}"]
        mounted = raw(f"project/{PACKAGE}/{name}.lean")
        text = original.decode()
        models = []
        if "LegacyExactSizeIterator" in text:
            anchor = "public import Aeneas\n"
            assert text.count(anchor) == 1
            text = text.replace(anchor, anchor + "public import LegacyExactSizeIteratorModel\n")
            models.append("LegacyExactSizeIterator")
        if name == "FunsExternal":
            for symbol in ("core.str.Str.len", "core.str.Str.as_bytes"):
                expected = definition(content["scalar/generated/FunsExternal_Template.lean"].decode(), "axiom", symbol)
                modeled = definition(content["scalar/lean/project/DirectCommandEmission639/FunsExternal.lean"].decode(), "def", symbol)
                assert definition(text, "axiom", symbol) == expected
                text = text.replace(expected, modeled)
                models.append(symbol)
        assert text.encode() == mounted and mount["modules"][name] == {
            "raw": binding(original), "mounted": binding(mounted), "renamed_control_matches": True, "models": models}
        if name.endswith("External"):
            declared.update(re.findall(r"^axiom\s+([\w.]+)", text, re.M))
        compiled[f"legacy-module-mount-{name}"] = f"{PACKAGE}/{name}"
    for label, module in compiled.items():
        receipt = json.loads(raw(f"logs/{label}.json"))
        assert receipt["exit"] == 0 and receipt["log"] == binding(raw(f"logs/{label}.log"))
        assert receipt["source"] == binding(raw(f"project/{module}.lean")) and receipt["product"]["bytes"] > 0
    roots = json.loads(raw("legacy-module-bytes-axioms.json"))
    closure = set(json.loads(raw("legacy-module-bytes-kernel-axioms.json"))["closure"])
    assert set(roots) == ROOTS and set().union(*(set(row) for row in roots.values())) <= closure
    assert closure <= declared | {"Classical.choice", "Quot.sound", "propext"} and "sorryAx" not in closure
    for label, expected, marker in (
        ("legacy-module-bytes-kernel", 0, f"Fresh default kernel accepted {len(ROOTS)} roots"),
        ("legacy-module-bytes-invalid-proof", 1, "declaration type mismatch, 'LegacyModuleBytes.exactLegacyPreimage'"),
    ):
        receipt = json.loads(raw(f"logs/{label}.json"))
        log = raw(f"logs/{label}.log")
        assert receipt["exit"] == expected and receipt["log"] == binding(log) and marker.encode() in log


def quality(content, subject):
    raw = lambda path: content["quality/" + path]
    result = json.loads(raw("canonical-result.json"))
    receipt = json.loads(raw("receipts/canonical.json"))
    profile = json.loads(raw("profile.json"))
    assert result["subject"] == json.loads(raw("subject.json")) == subject and profile["candidate_tree"] == TREE
    assert receipt == result["receipt"] and receipt["status"] == "finished"
    assert receipt["exit"] == 0 and receipt["stop"] is None
    assert receipt["wall_seconds"] <= profile["canonical_wall_seconds"]
    assert receipt["max_sampled_bytes"] <= profile["owned_limit_bytes"]
    assert result["steps"] == {key: {"passed": value[0], "ignored": value[1]} for key, value in COUNTS.items()}
    text = raw("receipts/canonical.log").decode()
    steps = re.split(r"^gates: (.+)$", text, flags=re.M)
    assert steps[1::2] == [*COUNTS, "OK"] and f"source tree {TREE}" in steps[0]
    for name, lines in zip(steps[1::2], steps[2::2], strict=True):
        tests = re.findall(r"^test result: ok\. (\d+) passed; 0 failed; (\d+) ignored;", lines, re.M)
        assert (sum(int(pair[0]) for pair in tests), sum(int(pair[1]) for pair in tests)) == COUNTS.get(name, (0, 0))
    assert b"scripts/gates.sh" in raw("test_native.sh")
    for metadata in ("final-workspace-metadata", "final-consumer-metadata"):
        actual = json.loads(raw(f"receipts/{metadata}.json"))
        assert actual["resolve"] and actual["workspace_members"]


def main():
    content = read_archive()
    subject, ir = acquisition(content)
    check_emitter(content, subject, ir)
    proof(content, subject, ir)
    quality(content, subject)
    print(f"Verified {len(ROOTS)} fresh Legacy module roots and {len(COUNTS)} canonical gates on {TREE}.")


if __name__ == "__main__":
    main()
