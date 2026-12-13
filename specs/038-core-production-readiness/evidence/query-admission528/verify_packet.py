"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile

FORMAT = "core038.query-admission528.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage528.tar.xz.part{slot:02d}"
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
    assert trial["tree"] == "302534b89c530d8d816c377f66583b3a2dc881f6"
    assert trial["base_tree"] == "4af88dfd825b39e9f7d554660067aa66e030fff6"
    source = files["source/typecheck.rs"]
    assert binding(source) == trial["source"]
    assert hashlib.sha1(f"blob {len(source)}\0".encode() + source).hexdigest() == trial["blob"]
    acquisition = read("source/QueryReporting528-receipt.json")
    emitted = read("source/result.json")
    assert acquisition["input_tree"] == trial["tree"] and emitted["trial"] == trial
    assert acquisition["exit"] == emitted["exit"] == read("source/DirectQueries528-receipt.json")["exit"] == 0
    assert acquisition["intermediate"] == emitted["ir"] == binding(files["source/DirectQueries528.llbc"])
    for filename, pin in emitted["products"].items():
        assert pin == binding(files[f"source/emitted/{filename}"])

    mounted = read("lean/query-source-binding.json")
    generated = files["lean/project/DirectQueryGenerated.lean"]
    assert mounted["mounted"] == binding(generated) and mounted["trial"] == trial
    assert all(emitted["products"][name] == pin for name, pin in mounted["products"].items())
    for module, label in read("lean/module-receipts.json").items():
        receipt = read(f"lean/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"lean/project/{module}.lean"])
        assert receipt["log"] == binding(files[f"lean/logs/{label}.log"])
    controls = read("lean/control-binding.json")
    assert set(controls) == {"QuerySwapsDifference", "QuerySkipsPredicateCheck"}
    for stem, change in controls.items():
        before, after = change["from"].encode(), change["to"].encode()
        mutated = files[f"lean/project/{stem}.lean"]
        assert generated.count(before) == 1
        assert generated.replace(b"DirectQueryGenerated", stem.encode()).replace(before, after) == mutated
        assert change["input"] == binding(generated)["sha256"] and change["rebound"] == binding(mutated)["sha256"]
        for name, exit_code in [(stem, 0), (stem + "Leaves", 0), (stem + "Proof", 1)]:
            receipt = read(f"lean/logs/{name}.json")
            log = files[f"lean/logs/{name}.log"]
            assert receipt["exit"] == exit_code and receipt["log"] == binding(log)
            assert receipt["source"] == binding(files[f"lean/project/{name}.lean"])
            if exit_code:
                assert b"Tactic `rfl` failed" in log
    for suffix, expected in (("fresh-kernel", 0), ("substituted-proof", 1)):
        label = "query-admission-replay-" + suffix
        replay = read(f"lean/logs/{label}.json")
        log = files[f"lean/logs/{label}.log"]
        assert replay["exit"] == expected and replay["log"] == binding(log)
        if expected == 0:
            assert b"Fresh default kernel accepted 11 roots" in log
            assert files["lean/project/ReplayQueryAdmission.lean"].count(b"`DirectQueryProvenance.countTree") == 2
        else:
            assert b"declaration type mismatch, 'DirectQueryProvenance.countTree'" in log

    query = read("native/query-qualification.json")
    candidate = read("native/candidate-qualification.json")
    policy = read("native/policy-qualification.json")
    assert candidate["source"] == policy["trial"] == query["trial"] == trial
    assert candidate["binary"] == policy["binary"] == query["candidate_binary"] != query["release_binary"]
    assert query["release"] == "ae316a7ae4d1e1a6d19cdbce369498aabdff9095"
    output = files["native/queries-release.jsonl"]
    assert binding(output) == query["outcomes"]
    expected = read("native/queries-expected.json")
    counts = {}
    seen = set()
    for line in output.splitlines():
        row = json.loads(line)
        path = row["path"]
        assert path not in seen
        seen.add(path)
        exact = expected[path]
        for form in ("text_admission", "wire_admission"):
            item = row[form]
            result = json.loads(item["report"])
            assert result["errors"] == exact
            assert result["ok"] == (item["module_debug"] is not None) == (not exact)
        name = exact[0]["code"] if exact else "accepted"
        counts[name] = counts.get(name, 0) + 1
    assert seen == expected.keys() and len(seen) == query["cases"] == 52 and counts == query["counts"]
    assert candidate["build"]["exit"] == candidate["tests"]["exit"] == 0
    results = re.findall(rb"test result: ok\. (\d+) passed; 0 failed", files["native/candidate-tests.log"])
    assert len(results) == 6 and sum(map(int, results)) == 31
    assert sum(entry["cases"] for entry in candidate["observations"].values()) == 1760
    assert policy["reads"]["cases"] + policy["queries"]["cases"] == 172
    return len(files)


if __name__ == "__main__":
    import sys

    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    print(f"Verified {verify(folder)} archive members")
