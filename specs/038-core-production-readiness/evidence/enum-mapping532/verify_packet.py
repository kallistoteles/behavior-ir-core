"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
from collections import Counter
from pathlib import Path
import re
import tarfile

FORMAT = "core038.enum-mapping532.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage532.tar.xz.part{slot:02d}"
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

    def read(name):
        return json.loads(files[name])

    trial = read("source/trial.json")
    assert trial["tree"] == "2681cd61dd798dc07764edc73a910433d929a850"
    assert trial["base_tree"] == "210406c96dd65aa0efb3cb1447078b61b9b989b7"
    source = files["source/typecheck.rs"]
    assert binding(source) == trial["source"]
    assert hashlib.sha1(f"blob {len(source)}\0".encode() + source).hexdigest() == trial["blob"]
    for folder_label, intermediate, output in (
        ("source", "EnumMapRoutes532", "DirectEnumMap532"),
        ("ordered", "OrderedMapping532", "DirectOrderedMapping532"),
    ):
        prefix = f"{folder_label}/"
        acquire = read(prefix + intermediate + "-receipt.json")
        translation = read(prefix + output + "-receipt.json")
        result = read(prefix + "result.json")
        assert acquire["input_tree"] == trial["tree"] and result["trial"] == trial
        assert acquire["exit"] == translation["exit"] == result["exit"] == 0
        assert acquire["intermediate"] == result["ir"] == binding(files[prefix + output + ".llbc"])
        for name, pin in result["products"].items():
            assert binding(files[prefix + "emitted/" + name]) == pin

    binding_receipt = read("lean/enum-map-source-binding.json")
    generated = files["lean/project/DirectEnumMapGenerated.lean"]
    assert binding_receipt["tree"] == trial["tree"] and binding_receipt["mounted"] == binding(generated)
    assert len(binding_receipt["ordered_mapping"]) == 9 and len(binding_receipt["reused"]) == 7
    assert set(binding_receipt["dispatcher_rust"]) == {"expr", "non_operator"}
    for module, label in read("lean/module-receipts.json").items():
        receipt = read(f"lean/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"lean/project/{module}.lean"])
        assert receipt["log"] == binding(files[f"lean/logs/{label}.log"])
    mutant = files["lean/project/EnumPermissionInverted.lean"]
    mutation = read("lean/enum-mutation.json")
    assert mutation["original"] == binding(generated) and mutation["mutant"] == binding(mutant)
    before, after = mutation["from"].encode(), mutation["to"].encode()
    assert generated.count(before) == 1
    assert generated.replace(b"DirectEnumMapGenerated.admit", b"EnumPermissionInverted.admit").replace(before, after) == mutant
    rejection = read("lean/logs/EnumPermissionInvertedProof.json")
    log = files["lean/logs/EnumPermissionInvertedProof.log"]
    assert rejection["exit"] == 1 and rejection["log"] == binding(log) and b"Tactic `apply` failed" in log
    for label, expected, product in (
        ("enum-fresh-kernel", 0, b"Fresh default kernel accepted 9 roots"),
        ("enum-substituted-proof", 1, b"declaration type mismatch, 'DirectEnumMapDispatch.exact'"),
    ):
        replay = read(f"lean/logs/{label}.json")
        output = files[f"lean/logs/{label}.log"]
        assert replay["exit"] == expected and replay["log"] == binding(output) and product in output

    candidate = read("native/candidate-qualification.json")
    comparison = read("native/enum-comparison.json")
    assert candidate["source"] == comparison["trial"] == trial
    assert candidate["tests"]["exit"] == candidate["build"]["exit"] == 0
    assert comparison["release_tree"] == "6380aa7156439f62404ac45faeab2ddeb52e4929"
    assert comparison["harness"] == binding(files["native/enum_observations.rs"])
    assert comparison["release"]["executable"] != comparison["candidate"]["executable"]
    encoded = files["native/enum-observations.jsonl"]
    assert comparison["release"]["run"]["log"] == comparison["candidate"]["run"]["log"] == binding(encoded)
    seen = set()
    outcomes = Counter()
    for line in encoded.splitlines():
        row = json.loads(line)
        key = (tuple(row["source_order"]), row["strict"], tuple(map(tuple, row["pairs"])))
        assert key not in seen
        seen.add(key)
        observation = row["observed"]
        if "admission_error" in observation:
            outcomes[json.loads(observation["admission_error"])["errors"][0]["code"]] += 1
        else:
            outcomes["admitted"] += 1
            for value in observation["transforms"]:
                outcomes["transformed" if "result" in value else "transform_refused"] += 1
    assert len(seen) == comparison["candidate"]["cases"] == comparison["release"]["cases"] == 1036
    assert outcomes == comparison["candidate"]["outcomes"] == comparison["release"]["outcomes"]
    assert sum(group["cases"] for group in candidate["observations"].values()) == 1954
    test_log = files["native/candidate-tests.log"]
    assert binding(test_log) == candidate["tests"]["log"]
    counts = re.findall(rb"test result: ok\. (\d+) passed; 0 failed", test_log)
    assert len(counts) == 8 and sum(map(int, counts)) == 53
    return len(files)


if __name__ == "__main__":
    import sys
    print(f"Verified {verify(Path(sys.argv[1]))} archive members")
