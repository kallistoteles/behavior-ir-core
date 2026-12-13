"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
from collections import Counter
from pathlib import Path
import re
import tarfile

FORMAT = "core038.enum-pairs533.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage533.tar.xz.part{slot:02d}"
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
    assert trial["tree"] == "eb1421916cc5365c5dabcb716f21ece93a1a2cf7"
    assert trial["base_tree"] == "2681cd61dd798dc07764edc73a910433d929a850"
    source = files["source/typecheck.rs"]
    assert binding(source) == trial["source"]
    assert hashlib.sha1(f"blob {len(source)}\0".encode() + source).hexdigest() == trial["blob"]
    acquisition = read("source/OrderedMapping533-receipt.json")
    result = read("source/result.json")
    translator = read("source/DirectOrderedMapping533-receipt.json")
    assert acquisition["input_tree"] == trial["tree"] and result["trial"] == trial
    assert acquisition["exit"] == translator["exit"] == result["exit"] == 0
    assert acquisition["intermediate"] == result["ir"] == binding(files["source/DirectOrderedMapping533.llbc"])
    for leaf, pin in result["products"].items():
        assert binding(files["source/emitted/" + leaf]) == pin
    native_bind = read("lean/enum-pair-source-binding.json")
    exact = files["lean/project/DirectEnumPairGenerated.lean"]
    assert native_bind["tree"] == trial["tree"] and native_bind["mounted"] == binding(exact)
    assert len(native_bind["stable_emitted"]) == 9 and len(native_bind["bound_definitions"]) == 3
    assert set(native_bind["retained_source_routes"]) == {"enum_map", "expr", "non_operator", "diagnostic_text"}
    for name, label in read("lean/module-receipts.json").items():
        receipt = read(f"lean/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"lean/project/{name}.lean"])
        assert receipt["log"] == binding(files[f"lean/logs/{label}.log"])
    mutation = read("lean/enum-pair-controls.json")
    assert set(mutation) == {"EnumChecksWrongSource", "EnumStoresWrongOffset"}
    for stem, change in mutation.items():
        mutant = files[f"lean/project/{stem}.lean"]
        before, after = change["from"].encode(), change["to"].encode()
        assert change["original"] == binding(exact) and change["mutant"] == binding(mutant)
        assert exact.count(before) == 1
        assert exact.replace(b"DirectEnumPairGenerated", stem.encode()).replace(before, after) == mutant
        red = read(f"lean/logs/{stem}-proof-rejected.json")
        output = files[f"lean/logs/{stem}-proof-rejected.log"]
        assert red["exit"] == 1 and red["log"] == binding(output) and change["expected_rejection"].encode() in output
        assert red["source"] == binding(files[f"lean/project/{stem}Proof.lean"])
    for label, status, marker in (
        ("enum-fresh-kernel", 0, b"Fresh default kernel accepted 6 roots"),
        ("enum-substituted-proof", 1, b"declaration type mismatch, 'DirectEnumPairDispatch.exact'"),
    ):
        receipt = read(f"lean/logs/{label}.json")
        output = files[f"lean/logs/{label}.log"]
        assert receipt["exit"] == status and receipt["log"] == binding(output) and marker in output
    candidate = read("native/candidate-qualification.json")
    comparison = read("native/enum-comparison.json")
    assert candidate["source"] == comparison["trial"] == trial
    assert candidate["tests"]["exit"] == candidate["build"]["exit"] == 0
    assert comparison["release_tree"] == "6380aa7156439f62404ac45faeab2ddeb52e4929"
    assert comparison["harness"] == binding(files["native/enum_observations.rs"])
    assert comparison["release"]["executable"] != comparison["candidate"]["executable"]
    output = files["native/enum-observations.jsonl"]
    assert comparison["release"]["run"]["log"] == comparison["candidate"]["run"]["log"] == binding(output)
    assert comparison["release"]["cases"] == comparison["candidate"]["cases"] == 1036
    cases = {(tuple(row["source_order"]), row["strict"], tuple(map(tuple, row["pairs"])))
             for row in map(json.loads, output.splitlines())}
    assert len(cases) == len(output.splitlines()) == 1036
    assert sum(group["cases"] for group in candidate["observations"].values()) == 1954
    tests = files["native/candidate-tests.log"]
    assert binding(tests) == candidate["tests"]["log"]
    counts = re.findall(rb"test result: ok\. (\d+) passed; 0 failed", tests)
    assert len(counts) == 8 and sum(map(int, counts)) == 53
    return len(files)


if __name__ == "__main__":
    import sys
    print(f"Verified {verify(Path(sys.argv[1]))} archive members")
