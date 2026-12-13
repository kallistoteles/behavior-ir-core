"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile

FORMAT = "core038.special-operators527.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage527.tar.xz.part{slot:02d}"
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

    def read(path):
        return json.loads(files[path])

    source_index = files["source/source-archive-index.json"]
    assert hashlib.sha1(f"blob {len(source_index)}\0".encode() + source_index).hexdigest() == "13add14ecf05b2c917d35a09b5325890d971d1c6"
    prior = json.loads(source_index)
    assert prior["format"] == "core038.ordinary-operator-registry526.v1"
    for dest, old in {
        "source/typecheck.rs": "source/typecheck.rs",
        "source/trial.json": "source/trial.json",
        "source/emitted/Funs.lean": "source/emitted/Funs.lean",
        "source/emitted/FunsExternal_Template.lean": "source/emitted/FunsExternal_Template.lean",
        "source/OperatorReporting526-receipt.json": "source/OperatorReporting526-receipt.json",
        "source/DirectOperators526-receipt.json": "source/DirectOperators526-receipt.json",
        "source/result.json": "source/result.json",
        "lean/project/DirectOperatorGenerated.lean": "lean/project/DirectOperatorGenerated.lean",
        "lean/operator-source-binding.json": "lean/operator-source-binding.json",
        "native/prior-qualification.json": "native/candidate-qualification.json",
        "native/prior-policy-qualification.json": "native/policy-qualification.json",
        "native/prior-tests.log": "native/candidate-tests.log",
    }.items():
        assert binding(files[dest]) == prior["files"][old]
    trial = read("source/trial.json")
    assert trial["tree"] == "4af88dfd825b39e9f7d554660067aa66e030fff6" and trial["source"] == binding(files["source/typecheck.rs"])
    acquisition = read("source/OperatorReporting526-receipt.json")
    translation = read("source/DirectOperators526-receipt.json")
    products = read("source/result.json")
    assert acquisition["exit"] == translation["exit"] == products["exit"] == 0
    assert acquisition["input_tree"] == trial["tree"] and products["trial"] == trial
    assert acquisition["intermediate"] == products["ir"]
    source_binding = read("lean/operator-source-binding.json")
    assert source_binding["emitted"] == products["products"]["Funs.lean"] == binding(files["source/emitted/Funs.lean"])
    assert source_binding["external"] == products["products"]["FunsExternal_Template.lean"] == binding(files["source/emitted/FunsExternal_Template.lean"])

    for name, label in read("lean/module-receipts.json").items():
        receipt = read(f"lean/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"lean/project/{name}.lean"])
        assert receipt["log"] == binding(files[f"lean/logs/{label}.log"])
    controls = read("lean/control-binding.json")
    mounted = files["lean/project/DirectOperatorGenerated.lean"]
    assert binding(mounted) == source_binding["module"] == controls["source"]
    scope = mounted[mounted.index(b"def DirectOperatorGenerated.operator\n"):]
    arm, = re.findall(rb"^  \| wire.OpName.Count =>\n([\s\S]*?)(?=\n  \| wire.OpName.Union =>)", scope, re.MULTILINE)
    assert controls["original_arm"] == binding(arm)
    original = """def reboundCount (boundary : DirectOperatorGenerated.Boundary)
    (self : admit.typecheck.Ctx) (args : Slice wire.WExpr) (loc : wire.Loc) :
    Result ((Option semantic.expr.Expr) × admit.typecheck.Ctx × (admit.typecheck.Ctx → admit.typecheck.Ctx)) := do
""".encode() + b"\n".join(line[2:] for line in arm.splitlines())
    variants = {
        "ReboundOriginalCount": original,
        "ReboundIgnoresQueryGuard": original.replace(b"  if b\n", b"  if (if False then b else true)\n"),
        "ReboundCountIsBoolean": original.replace(b"semantic.types.Type.Int l", b"semantic.types.Type.Bool l"),
    }
    assert controls["variants"].keys() == variants.keys()
    for name, variant in variants.items():
        check = controls["variants"][name]
        data = files[f"lean/project/{name}.lean"]
        receipt = read(f"lean/logs/{name}.json")
        log = files[f"lean/logs/{name}.log"]
        assert binding(data) == check["source"] == receipt["source"]
        assert binding(variant) == check["definition"] and variant in data
        assert receipt["exit"] == check["expected"] == int(variant != original)
        assert binding(log) == receipt["log"]
        if variant != original:
            assert b"unsolved goals" in log and b"unknownIdentifier" not in log and b"Variable name" not in log
    for suffix, code, message in (("fresh-kernel", 0, b"Fresh default kernel accepted 10 roots"),
            ("substituted-proof", 1, b"declaration type mismatch, 'DirectSpecialOperatorTrees.count'")):
        label = f"lean/logs/special-operators-replay-{suffix}"
        log = files[label + ".log"]
        receipt = read(label + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and message in log
    manifest = read("native/prior-qualification.json")
    policy = read("native/prior-policy-qualification.json")
    observed = read("native/native-qualification.json")
    assert manifest["source"] == policy["trial"] == observed["trial"] == trial
    assert manifest["binary"] == policy["binary"] == observed["binary"] != observed["release_binary"]
    assert manifest["tests"]["exit"] == 0 and manifest["tests"]["log"] == binding(files["native/prior-tests.log"])
    assert sorted(map(int, re.findall(rb"test result: ok\. (\d+) passed; 0 failed", files["native/prior-tests.log"]))) == [3, 4, 5, 5, 5, 9]
    comparisons = sum(x["cases"] for x in manifest["observations"].values()) + policy["queries"]["cases"] + policy["reads"]["cases"]
    assert comparisons == 1890
    expected = read("native/special-expected.json")
    corpus = read("native/special-corpus.json")
    actual = files["native/special-release.jsonl"]
    assert binding(actual) == observed["outcomes"]
    assert {row["path"] for row in corpus} == expected.keys() and len(corpus) == observed["cases"] == 42
    counts, matched = {}, set()
    for row in map(json.loads, actual.splitlines()):
        key = row["path"]
        assert key not in matched
        matched.add(key)
        for method in ("text_admission", "wire_admission"):
            output = row[method]
            detail = json.loads(output["report"])
            assert detail["errors"] == expected[key] and detail["ok"] == (output["module_debug"] is not None) == (not expected[key])
        category = expected[key][0]["code"] if expected[key] else "accepted"
        counts[category] = counts.get(category, 0) + 1
    assert matched == expected.keys() and counts == observed["counts"]
    assert observed["cases"] + comparisons == 1932
    return len(files)


if __name__ == "__main__":
    print(f"Verified {verify(Path(__file__).absolute().parent)} archive entries, ten proof roots and 42 new complete comparisons.")
