"""Verify the independently published source, proof receipts and comparisons."""

from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile

FORMAT = "core038.derived-call-correspondence514.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage514.tar.xz.part{slot:02d}"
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




def verify(folder):
    files = load_bytes(folder)

    def json_file(path):
        return json.loads(files[path])

    source = json_file("source/result.json")
    assert source["exit"] == 0
    assert source["source"]["tree"] == "379c7c17f4717aaebc9ab4fd08aa26e26bb74b3a"
    before = json_file("source/source-before.json")
    for path in ("admit/typecheck.rs", "semantic/types.rs", "semantic/expr.rs"):
        assert binding(files[f"source/{path}"]) == before["files"][f"crates/behavior-core/src/{path}"]
    raw = files["source/emitted/Funs.lean"]
    assert binding(raw) == source["products"]["Funs.lean"]
    translation = json_file("source/complete-module-binding.json")
    assert binding(raw) == translation["Funs"]["emitted"]
    checked = files["source/checked/Funs.lean"]
    assert binding(checked) == translation["Funs"]["checked"]
    for part in ("FunsExternal", "Types", "TypesExternal"):
        assert binding(files[f"source/checked/{part}.lean"]) == translation[part]["checked"]

    modules = json_file("lean/module-receipts.json")
    for module, label in modules.items():
        receipt = json_file(f"lean/logs/{label}.json")
        log = files[f"lean/logs/{label}.log"]
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"lean/project/{module}.lean"])
        assert receipt["log"] == binding(log)

    controls = json_file("lean/control-binding.json")
    emitted = {}
    for family, base in (("named", "named_param"), ("candidate", "candidate_arguments_only")):
        labels = (base + "_loop.body", base + "_loop", base)
        definitions = []
        for label in labels:
            pattern = rb"^def admit\.typecheck\." + re.escape(label.encode()) + rb"\n[\s\S]*?(?=\n/--)"
            definition, = re.findall(pattern, checked, re.MULTILINE)
            assert definition in raw
            definitions.append(definition)
        emitted[family] = b"\n".join(definitions)
        assert controls["emitted"][family] == binding(emitted[family])

    original = files["lean/project/ReboundOriginalCallBindings.lean"]
    for family, old, updated, variant in (
            ("named", b"if b\n    then ok (done index)", b"if !b\n    then ok (done index)", "ReboundWrongNameMatch"),
            ("candidate", b"if b\n    then let index1", b"if !b\n    then let index1", "ReboundWrongCandidateMatch")):
        source_region = re.sub(rb"admit\.typecheck\.(named_param|candidate_arguments_only)", rb"ReboundCallChecks.\1", emitted[family])
        source_region = source_region.replace(b"def ReboundCallChecks.", b"noncomputable def ReboundCallChecks.")
        assert original.count(source_region) == 1 and source_region.count(old) == 1
        assert files[f"lean/project/{variant}.lean"] == original.replace(source_region, source_region.replace(old, updated))
    for name, result in controls["variants"].items():
        compiled = files[f"lean/project/{name}.lean"]
        receipt = json_file(f"lean/logs/{name}.json")
        log = files[f"lean/logs/{name}.log"]
        assert receipt["exit"] == result["expect"] and receipt["source"] == binding(compiled) == result["module"]
        assert receipt["log"] == binding(log)
        if name == "ReboundWrongNameMatch":
            assert b"Type mismatch: After simplification" in log and b"scope" in log
        if name == "ReboundWrongCandidateMatch":
            assert b"`simp` made no progress" in log

    for suffix, code in (("fresh-kernel", 0), ("substituted-proof", 1)):
        label = f"lean/logs/call-binding-{suffix}"
        receipt = json_file(label + ".json")
        log = files[label + ".log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log)
        if code:
            assert b"declaration type mismatch, 'NativeExactDerivedCall.exactFromOrderedRegistry'" in log
        else:
            assert b"Fresh default kernel accepted 8 roots" in log

    comparison = json_file("native/comparison.json")
    assert comparison["trial_tree"] == source["source"]["tree"]
    assert comparison["trial_binary"] != comparison["release_binary"]
    records = files["native/release.jsonl"]
    assert binding(records) == comparison["outcomes"]
    expected = json_file("native/expected.json")
    totals = Counter()
    seen = set()
    for data in records.splitlines():
        case = json.loads(data)
        key = case["path"]
        assert key not in seen
        seen.add(key)
        errors = expected[key]
        for form in ("text_admission", "wire_admission"):
            observation = case[form]
            report = json.loads(observation["report"])
            assert report["errors"] == errors
            assert report["ok"] == (observation["module_debug"] is not None) == (not errors)
        totals[errors[0]["code"] if errors else "accepted"] += 1
    assert seen == expected.keys() and len(seen) == comparison["cases"] == 42
    assert dict(totals) == comparison["counts"]
    assert totals["accepted"] == 6
    return len(files)


if __name__ == "__main__":
    print(f"Verified {verify(Path(__file__).absolute().parent)} archive entries, eight proof roots and 42 public results.")
