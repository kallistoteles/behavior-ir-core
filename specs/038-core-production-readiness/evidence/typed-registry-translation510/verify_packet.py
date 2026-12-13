"""Verify the archive receipts, generated-source bytes and native outcomes."""

from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.typed-registry-translation510.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage510.tar.xz.part{slot:02d}"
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

    source = json_file("source/composition.json")
    translated = json_file("translation/result.json")
    assert translated["source"]["tree"] == source["tree"]
    assert translated["exit"] == 0 and len(translated["products"]) == 6
    assert json_file("translation/source-after.json")["unchanged"] is True
    assert {name: binding(files[f"translation/emitted/{name}"]) for name in translated["products"]} == translated["products"]
    assert {tuple(row["path"]) for row in json_file("translation/opaque-declarations.json") if row["reached"]} == {
        ("behavior_core", "semantic", "types", "fmt"), ("behavior_core", "admit", "hash", "sha256_chunks")}
    assert translated["input"] == json_file("translation/whole-acquisition-receipt.json")["intermediate"]
    assert json_file("translation/OrderedTypedRegistry510-receipt.json")["exit"] == 0
    before = json_file("translation/source-before.json")
    for path in source["paths"]:
        assert binding(files[f"source/{path}"]) == before["files"][path]
    generated = files["translation/emitted/Funs.lean"]
    assert b"def admit.resolve.params\n" in generated and b"def admit.typecheck.derived_item\n" in generated
    checked = files["lean/checked/Funs.lean"]
    assert checked == generated.replace(b"public import Aeneas\n", b"public import Aeneas\npublic import RecursiveLoopOrder\n")
    for component, pins in json_file("lean/complete-module-binding.json").items():
        template = component + ("_Template" if component.endswith("External") else "")
        assert binding(files[f"translation/emitted/{template}.lean"]) == pins["emitted"]
        assert binding(files[f"lean/checked/{component}.lean"]) == pins["checked"]
        compiled = json_file(f"lean/OrderedTypedRegistry510-{component}.json")
        assert compiled["exit"] == 0 and compiled["source"] == pins["checked"]

    for mode, size, expected_file, observations_file, comparison_file in (
            ("derived", 384, "expected.json", "release.jsonl", "compare.json"),
            ("action", 30, "action-state-expected.json", "action-state-release.jsonl", "action-state-comparison.json")):
        results = json_file(f"native/{comparison_file}")
        assert results["trial_tree"] == source["tree"]
        assert results["trial_binary"] != results["release_binary"]
        data = files[f"native/{observations_file}"]
        assert binding(data) == results["outcomes"]
        expected = json_file(f"native/{expected_file}")
        found = Counter()
        paths = set()
        for line in data.splitlines():
            row = json.loads(line)
            name = row["path"]
            assert name not in paths, (mode, name)
            paths.add(name)
            errors = expected[name]
            for interface in ("text_admission", "wire_admission"):
                observation = row[interface]
                report = json.loads(observation["report"])
                assert report["errors"] == errors
                assert report["ok"] == (observation["module_debug"] is not None) == (not errors)
            found[errors[0]["code"] if errors else "accepted"] += 1
        assert paths == expected.keys() and len(paths) == results["cases"] == size
        assert found == results["counts"]
    native = json_file("native/recursive-native-admission.json")
    assert native["source"]["tree"] == source["tree"] and native["tests"]["exit"] == 0
    assert sum(group["cases"] for group in native["comparisons"].values()) == 356

    for suffix, code in (("fresh-kernel", 0), ("substituted-proof", 1)):
        label = f"graph/graph-refresh-{suffix}"
        receipt = json_file(label + ".json")
        log = files[label + ".log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log)
        if code:
            assert b"declaration type mismatch, 'NativeGraphRefreshLoop.preservesOnLoop'" in log
        else:
            assert b"Fresh default kernel accepted 2 roots" in log and b"closure contained 4735 declarations" in log

    for name in ("NativeStateParameterScan", "NativeParameterDisposition"):
        receipt = f"lean/{name}.json"
        if receipt in files:
            assert json_file(receipt)["exit"] == 0
            assert json_file(receipt)["source"] == binding(files[f"lean/{name}.lean"])
    if "lean/parameter-disposition-fresh-kernel.json" in files:
        for suffix, code in (("fresh-kernel", 0), ("substituted-proof", 1)):
            label = f"lean/parameter-disposition-{suffix}"
            receipt = json_file(label + ".json")
            log = files[label + ".log"]
            assert receipt["exit"] == code and receipt["log"] == binding(log)
            if code:
                assert b"declaration type mismatch, 'NativeParameterDisposition.exactDisposition'" in log
            else:
                assert b"Fresh default kernel accepted 2 roots" in log and b"closure contained 5268 declarations" in log
    return len(files)


if __name__ == "__main__":
    print(f"Verified the translated scope, four Lean modules, two graph proof roots, 414 targeted native outcomes and {verify(Path(__file__).absolute().parent)} archive entries.")
