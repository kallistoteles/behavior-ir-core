"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
from pathlib import Path
import re
import tarfile

FORMAT = "core038.predicate-context529.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage529.tar.xz.part{slot:02d}"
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

    prior_bytes = files["source/stage528-archive-index.json"]
    assert hashlib.sha1(f"blob {len(prior_bytes)}\0".encode() + prior_bytes).hexdigest() == "432b853d947550c859d6eaad4bf979f464d6e8f7"
    prior = json.loads(prior_bytes)
    assert binding(files["source/typecheck.rs"]) == prior["files"]["source/typecheck.rs"]
    assert binding(files["source/trial.json"]) == prior["files"]["source/trial.json"]
    assert binding(files["native/prior-qualification.json"]) == prior["files"]["native/candidate-qualification.json"]
    trial = read("source/trial.json")
    assert trial["tree"] == "302534b89c530d8d816c377f66583b3a2dc881f6"
    source = files["source/typecheck.rs"]
    assert binding(source) == trial["source"]
    assert hashlib.sha1(f"blob {len(source)}\0".encode() + source).hexdigest() == trial["blob"]
    acquisition = read("source/PredicateContext529-receipt.json")
    emitted = read("source/result.json")
    assert acquisition["input_tree"] == trial["tree"] and emitted["trial"] == trial
    assert acquisition["exit"] == emitted["exit"] == read("source/DirectPredicates529-receipt.json")["exit"] == 0
    assert acquisition["intermediate"] == emitted["ir"] == binding(files["source/DirectPredicates529.llbc"])
    for filename, pin in emitted["products"].items():
        assert pin == binding(files[f"source/emitted/{filename}"])

    mounted = read("lean/predicate-source-binding.json")
    generated = files["lean/project/DirectPredicateGenerated.lean"]
    assert mounted["mounted"] == binding(generated) and mounted["source_tree"] == trial["tree"]
    assert len(mounted["unchanged"]) == 29
    assert all(emitted["products"][name] == pin for name, pin in mounted["products"].items())
    for module, label in read("lean/module-receipts.json").items():
        receipt = read(f"lean/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"lean/project/{module}.lean"])
        assert receipt["log"] == binding(files[f"lean/logs/{label}.log"])
    controls = read("lean/control-binding.json")
    assert set(controls) == {"PredicateEnablesQueries", "PredicateKeepsOuterScope"}
    for stem, change in controls.items():
        before, after = change["from"].encode(), change["to"].encode()
        mutated = files[f"lean/project/{stem}.lean"]
        assert generated.count(before) == 1
        assert generated.replace(b"DirectPredicateGenerated", stem.encode()).replace(before, after) == mutated
        assert change["input"] == binding(generated)["sha256"] and change["mutant"] == binding(mutated)["sha256"]
        for name, exit_code in [(stem, 0), (stem + "Proof", 1)]:
            label = name + "-replay"
            receipt = read(f"lean/logs/{label}.json")
            log = files[f"lean/logs/{label}.log"]
            assert receipt["exit"] == exit_code and receipt["log"] == binding(log)
            assert receipt["source"] == binding(files[f"lean/project/{name}.lean"])
            if exit_code:
                failure = b"'change' tactic failed" if stem == "PredicateEnablesQueries" else b"Tactic `rewrite` failed"
                assert failure in log
    for suffix, expected in (("fresh-kernel", 0), ("substituted-proof", 1)):
        label = "predicate-replay-" + suffix
        replay = read(f"lean/logs/{label}.json")
        log = files[f"lean/logs/{label}.log"]
        assert replay["exit"] == expected and replay["log"] == binding(log)
        if expected == 0:
            assert b"Fresh default kernel accepted 13 roots" in log
            assert files["lean/project/ReplayPredicate.lean"].count(b"`DirectPredicateQuery.countTree") == 2
        else:
            assert b"declaration type mismatch, 'DirectPredicateQuery.countTree'" in log

    predicates = read("native/predicate-qualification.json")
    candidate = read("native/prior-qualification.json")
    assert candidate["source"] == predicates["trial"] == trial
    assert candidate["binary"] == predicates["candidate_binary"] != predicates["release_binary"]
    assert predicates["release"] == "ae316a7ae4d1e1a6d19cdbce369498aabdff9095"
    output = files["native/predicates-release.jsonl"]
    assert binding(output) == predicates["outcomes"]
    expected = read("native/predicates-expected.json")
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
    assert seen == expected.keys() and len(seen) == predicates["cases"] == 30 and counts == predicates["counts"]
    assert candidate["build"]["exit"] == candidate["tests"]["exit"] == 0
    assert sum(entry["cases"] for entry in candidate["observations"].values()) == 1760
    return len(files)


if __name__ == "__main__":
    import sys

    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent
    print(f"Verified {verify(folder)} archive members")
