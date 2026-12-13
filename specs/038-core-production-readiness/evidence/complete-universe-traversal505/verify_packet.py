"""Verify the archived traversal theorem, controls and clone diagnosis."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile

PRIOR = "0ccae8653cefb639969978d50ab48bc421207c1c"
PRIOR_INDEX_SHA = "e8ebc777f74adf9c0098b4e8d504ea50ded39b1da803020d34369b3486ef8589"
TRAVERSAL_TREE = "08947921bc6994fb6621f34ce88b2954e236687d"
CLONE_TREE = "f46a5fd4111406d38e17ce19689b9e08a221b3bb"
RELEASE = "ae316a7ae4d1e1a6d19cdbce369498aabdff9095"
RELEASE_TREE = "6380aa7156439f62404ac45faeab2ddeb52e4929"


def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def read_archive(root):
    index = json.loads((root / "archive-index.json").read_bytes())
    assert index["format"] == "core038.complete-universe-traversal505.v1"
    chunks = []
    for number, item in enumerate(index["parts"], 1):
        name = f"stage505.tar.xz.part{number:02}"
        assert item["name"] == name
        data = (root / name).read_bytes()
        assert len(data) <= 45000 and binding(data) == item["binding"]
        chunks.append(data)
    payload = b"".join(chunks)
    assert len(payload) < 3 * 1024**2 and binding(payload) == index["archive"]
    files = {}
    with tarfile.open(fileobj=BytesIO(payload), mode="r:xz") as tar:
        for item in tar:
            name = PurePosixPath(item.name)
            assert item.isfile() and not name.is_absolute() and ".." not in name.parts
            assert item.size <= 16 * 1024**2 and item.name not in files
            with tar.extractfile(item) as stream:
                files[item.name] = stream.read()
    assert {name: binding(data) for name, data in files.items()} == index["files"]
    return files


def verify(root):
    files = read_archive(root)

    def obj(name):
        return json.loads(files[name])

    prior = obj("prior/archive-index.json")
    assert binding(files["prior/archive-index.json"])["sha256"] == PRIOR_INDEX_SHA
    assert obj("prior/branch-source.json")["commit"] == PRIOR
    for path in ("scope/result.json", "proof/compiled-source/Funs.lean", "proof/NativeUniverseStep.lean",
                 "proof/NativeTraversalOrder.lean", "proof/complete-module-binding.json"):
        assert prior["files"][path] == binding(files[f"prior/{path}"])
    assert obj("prior/scope/result.json")["source"]["tree"] == TRAVERSAL_TREE
    checked = files["prior/proof/compiled-source/Funs.lean"]
    for label, module in (("native-traversal-whole-checked", "NativeUniverseTraversal"),
                          ("native-meaning-ranked-checked", "NativeUniverseMeaning"),
                          ("native-rank-attached-map", "NativeUniverseRank"),
                          ("UniverseRankChecks", "UniverseRankChecks")):
        receipt = obj(f"proof/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"proof/{module}.lean"])
        assert receipt["log"] == binding(files[f"proof/logs/{label}.log"])
    for label, code, message in (
        ("rank-fresh-kernel", 0, b"Fresh default kernel accepted 9 roots"),
        ("rank-substituted-proof", 1, b"declaration type mismatch, 'NativeUniverseRank.exactFromDependencyOrder'"),
        ("wrong-initial-flags-rejected", 1, b"universe_use_loop initial derived true false"),
    ):
        receipt = obj(f"proof/logs/{label}.json")
        log = files[f"proof/logs/{label}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and message in log
    assert obj("proof/logs/wrong-initial-flags-rejected.json")["source"] == binding(files["proof/NativeUniverseTraversal.lean"])
    initial = b"admit.typecheck.universe_use_loop stack derived false false"
    assert checked.count(initial) == 1
    control = obj("proof/logs/wrong-initial-flags-build.json")
    assert control["exit"] == 0
    assert control["source"] == binding(checked.replace(initial, initial.replace(b"false false", b"true false")))
    for label, path in (("wrong-initial-flags-child-proof", "proof/NativeTraversalOrder.lean"),
                        ("wrong-initial-flags-step-proof", "proof/NativeUniverseStep.lean")):
        receipt = obj(f"proof/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"prior/{path}"])

    trial = obj("clone/composition.json")
    observed = obj("clone/clone-comparison.json")
    native = obj("clone/recursive-native-admission.json")
    assert trial["previous_trial"] == TRAVERSAL_TREE
    assert trial["tree"] == observed["trial_tree"] == native["source"]["tree"] == CLONE_TREE
    assert observed["release"] == RELEASE and observed["release_tree"] == RELEASE_TREE
    assert observed["driver"] == binding(files["clone/wire_type_observations.rs"])
    release = files["clone/release-clone.jsonl"]
    archive_rows = [json.loads(row) for row in release.splitlines()]
    assert len(archive_rows) == observed["cases"] == 175
    assert {(row["case"], row["depth"]) for row in archive_rows} == {
        (case, depth) for case in range(35) for depth in (0, 1, 4, 16, 32)}
    for role, result in observed["arms"].items():
        assert role in ("release", "candidate")
        assert result["run"]["exit"] == result["link"]["exit"] == 0
        assert result["run"]["log"] == binding(release)
    assert observed["arms"]["release"]["binary"] != observed["arms"]["candidate"]["binary"]
    assert observed["arms"]["candidate"]["libraries"]["behavior_core"] == native["library"]
    assert native["tests"]["exit"] == 0 and native["tests"]["log"] == binding(files["clone/recursive-existing-tests.log"])
    assert len(re.findall(rb"test result: ok\. \d+ passed; 0 failed;", files["clone/recursive-existing-tests.log"])) == 8
    previously = sum(check["cases"] for check in native["comparisons"].values())
    assert previously == 356
    direct = obj("clone/stage504-universe-comparison.json")
    original = obj("clone/stage503-universe-comparison.json")
    assert direct["candidate_binary"] != original["candidate_binary"]
    assert {key: value for key, value in direct.items() if key != "candidate_binary"} == {
        key: value for key, value in original.items() if key != "candidate_binary"}
    assert direct["cases"] == 168
    translation = obj("clone/result.json")
    acquired = obj("clone/whole-acquisition-receipt.json")
    recorded = obj("clone/RecursiveExpression504-receipt.json")
    assert translation["source"]["tree"] == acquired["input_tree"] == CLONE_TREE
    assert translation["input"] == acquired["intermediate"] and acquired["exit"] == 0
    assert translation["exit"] == recorded["exit"] == 2 and recorded["stop"] is None and not translation["products"]
    assert "crate::admit::typecheck::universe_use" not in obj("clone/scope.json")["explicit_opaque_items"]
    for channel, message in (("stdout", b"could not find the information for item 'filter'"),
                             ("stderr", b"Post-processed translated transparent functions:")):
        log = files[f"clone/RecursiveExpression504.{channel}"]
        assert recorded[channel] == binding(log) and message in log
    return {"kernel_roots": 9, "negative_controls": 2, "clone_comparisons": len(archive_rows),
            "previous_observations": previously, "transitive_use_comparisons": direct["cases"],
            "rust_suites": 8, "whole_translation_exit": 2}


if __name__ == "__main__":
    assert len(sys.argv) == 2, "Pass the path to the published evidence directory"
    print(json.dumps(verify(Path(sys.argv[1])), sort_keys=True))
