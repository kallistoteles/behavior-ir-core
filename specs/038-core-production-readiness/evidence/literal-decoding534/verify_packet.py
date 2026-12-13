"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
from collections import Counter
from collections import Counter
from pathlib import Path
import re
import tarfile

FORMAT = "core038.literal-decoding534.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage534.tar.xz.part{slot:02d}"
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
    assert trial["tree"] == "c2a81437f625787a1a4020986b07919d5efe6ead"
    assert trial["base_tree"] == "eb1421916cc5365c5dabcb716f21ece93a1a2cf7"
    sources = {"crates/behavior-core/src/admit/typecheck.rs": "source/typecheck.rs",
               "crates/behavior-core/src/semantic/value.rs": "source/value.rs"}
    assert trial["sources"].keys() == sources.keys()
    for path, leaf in sources.items():
        data = files[leaf]
        assert binding(data) == trial["sources"][path]["binding"]
        assert hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() == trial["sources"][path]["blob"]
    for section, acquire, translated, tree in (
        ("source", "CandidateLiteral534", "DirectCandidateLiteral534", trial["tree"]),
        ("baseline", "ScalarLiteral534", "DirectScalarLiteral534", trial["base_tree"]),
    ):
        prefix = section + "/"
        extraction = read(prefix + acquire + "-receipt.json")
        translation = read(prefix + translated + "-receipt.json")
        result = read(prefix + "result.json")
        assert extraction["input_tree"] == result["trial"]["tree"] == tree
        assert extraction["exit"] == translation["exit"] == result["exit"] == 0
        assert extraction["intermediate"] == result["ir"] == binding(files[prefix + translated + ".llbc"])
        for leaf, pin in result["products"].items():
            assert binding(files[prefix + "emitted/" + leaf]) == pin
    binder = read("lean/literal-source-binding.json")
    generated = files["lean/project/DirectLiteralGenerated.lean"]
    assert binder["tree"] == trial["tree"] and binder["mounted"] == binding(generated)
    assert len(binder["stable"]) == 14 and len(binder["bound"]) == 10 and len(binder["retained_source_routes"]) == 6
    assert binder["after_guards"] == binding(files["lean/project/DirectLiteralSelected.lean"])
    assert binder["literal_binding"] == binding(files["lean/project/DirectLiteralBinding.lean"])
    for name, label in read("lean/module-receipts.json").items():
        receipt = read(f"lean/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"lean/project/{name}.lean"])
        assert receipt["log"] == binding(files[f"lean/logs/{label}.log"])
    controls = read("lean/literal-controls.json")
    assert set(controls) == {"LiteralSkipsFloat", "LiteralUsesGridForRange"}
    for stem, change in controls.items():
        mutant = files[f"lean/project/{stem}.lean"]
        symbol = change["symbol"].encode()
        start = generated.index(b"def " + symbol)
        end = generated.index(change["method_boundary"].encode(), start)
        before, after = change["from"].encode(), change["to"].encode()
        emitted = generated[start:end].rstrip()
        assert emitted.count(before) == 1
        renamed = emitted.replace(symbol, (stem + "." + change["symbol"].split(".")[-1]).encode()).replace(before, after)
        assert renamed in mutant
        assert change["source"] == binding(generated) and change["mutant"] == binding(mutant)
        red = read(f"lean/logs/{stem}Proof.json")
        output = files[f"lean/logs/{stem}Proof.log"]
        assert red["exit"] == 1 and red["log"] == binding(output) and b"error:" in output
        assert red["source"] == binding(files[f"lean/project/{stem}Proof.lean"])
    for label, status, marker in (
        ("literal-fresh-replay", 0, b"Fresh default kernel accepted 8 roots"),
        ("literal-rejected-replay", 1, b"declaration type mismatch, 'DirectLiteralDispatch.exact'"),
    ):
        receipt = read(f"lean/logs/{label}.json")
        output = files[f"lean/logs/{label}.log"]
        assert receipt["exit"] == status and receipt["log"] == binding(output) and marker in output
    candidate = read("native/candidate-qualification.json")
    comparison = read("native/enum-comparison.json")
    literal = read("native/literal-qualification.json")
    assert candidate["source"] == comparison["trial"] == literal["trial"] == trial
    assert candidate["binary"] == literal["candidate_binary"] != literal["release_binary"]
    assert candidate["tests"]["exit"] == candidate["build"]["exit"] == 0
    assert comparison["release_tree"] == "6380aa7156439f62404ac45faeab2ddeb52e4929"
    assert comparison["harness"] == binding(files["native/enum_observations.rs"])
    assert comparison["release"]["executable"] != comparison["candidate"]["executable"]
    enum_output = files["native/enum-observations.jsonl"]
    assert comparison["release"]["run"]["log"] == comparison["candidate"]["run"]["log"] == binding(enum_output)
    assert comparison["release"]["cases"] == comparison["candidate"]["cases"] == len(enum_output.splitlines()) == 1036
    encoded = files["native/literal-release.jsonl"]
    assert binding(encoded) == literal["outcomes"]
    assert literal["release"] == "ae316a7ae4d1e1a6d19cdbce369498aabdff9095"
    expected = read("native/literal-expected.json")
    assert {row["path"] for row in read("native/literal-corpus.json")} == expected.keys()
    seen = set()
    counts = Counter()
    for row in map(json.loads, encoded.splitlines()):
        path = row["path"]
        assert path not in seen
        seen.add(path)
        faults = expected[path]
        assert row["text_admission"] == row["wire_admission"]
        report = json.loads(row["text_admission"]["report"])
        assert report["errors"] == faults
        assert report["ok"] == (row["text_admission"]["module_debug"] is not None) == (not faults)
        counts[faults[0]["code"] if faults else "accepted"] += 1
    assert seen == expected.keys() and len(seen) == literal["cases"] == 91
    assert counts == literal["counts"]
    assert sum(group["cases"] for group in candidate["observations"].values()) == 1954
    tests = files["native/candidate-tests.log"]
    assert binding(tests) == candidate["tests"]["log"]
    results = re.findall(rb"test result: ok\. (\d+) passed; 0 failed", tests)
    assert len(results) == 8 and sum(map(int, results)) == 53
    return len(files)


if __name__ == "__main__":
    import sys
    print(f"Verified {verify(Path(sys.argv[1]))} archive members")
