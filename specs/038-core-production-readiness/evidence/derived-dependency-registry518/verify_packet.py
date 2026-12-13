"""Verify the independently published source, proof receipts and comparisons."""

from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile

FORMAT = "core038.derived-dependency-registry518.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage518.tar.xz.part{slot:02d}"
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




def declaration(raw, symbol):
    body, = re.findall(rb"^def " + re.escape(symbol) + rb"\n[\s\S]*?(?=\n\n/--)", raw, re.MULTILINE)
    return body


def verify(folder):
    files = load_bytes(folder)

    def read(path):
        return json.loads(files[path])

    binding_receipt = read("lean/bound-graph-source.json")
    trial_graph = files["source/registry/admit/graph.rs"]
    release_graph = files["source/release/graph.rs"]
    assert trial_graph != release_graph
    raw_object = b"blob " + str(len(release_graph)).encode() + b"\x00" + release_graph
    _, _, git_object, raw_path = files["source/release/graph-object.txt"].split()
    assert raw_path == b"crates/behavior-core/src/admit/graph.rs"
    assert hashlib.sha1(raw_object).hexdigest().encode() == git_object == b"d00f037f1e6ad1fa21f9b3060d4b91e24b1f7652"
    outer = lambda source: source.split(b"    let mut order = Vec::new();\n", 1)[1].split(b"    Ok(order)", 1)[0]
    assert outer(trial_graph) == outer(release_graph)
    assert binding(trial_graph) == binding_receipt["rust_graph"]
    accepted = {"graph": "e7de9cb268ff0fa437a602994c374246eb11cb83", "registry": "379c7c17f4717aaebc9ab4fd08aa26e26bb74b3a"}
    for variant, tree in accepted.items():
        result = read(f"source/{variant}/result.json")
        before = read(f"source/{variant}/source-before.json")
        assert result["exit"] == 0 and result["source"]["tree"] == tree
        assert before["files"]["crates/behavior-core/src/admit/graph.rs"] == binding(trial_graph)
        translation = read(f"source/{variant}/complete-module-binding.json")
        emitted = binding(files[f"source/{variant}/emitted/Funs.lean"])
        assert emitted == result["products"]["Funs.lean"] == translation["Funs"]["emitted"]
        for part in ("TypesExternal", "Types", "FunsExternal", "Funs"):
            digest = binding(files[f"source/{variant}/checked/{part}.lean"])
            side = "graph" if variant == "graph" else "current"
            assert digest == translation[part]["checked"] == binding_receipt[side][part]
    before = read("source/registry/source-before.json")["files"]
    for path in ("admit/mod.rs", "admit/typecheck.rs"):
        assert before[f"crates/behavior-core/src/{path}"] == binding(files[f"source/registry/{path}"])
    mounted = files["lean/project/NativeGraphAlongsideRegistry.lean"]
    assert binding(mounted) == binding_receipt["composed"]
    for suffix in (b"_loop2.body", b"_loop2", b"_loop3_loop0.body", b"_loop3_loop0", b"_loop3.body", b"_loop3"):
        symbol = b"admit.graph.evaluation_order" + suffix
        emitted = declaration(files["source/graph/emitted/Funs.lean"], symbol)
        assert emitted == declaration(mounted, symbol)

    for module, label in read("lean/module-receipts.json").items():
        receipt = read(f"lean/logs/{label}.json")
        assert receipt["exit"] == 0 and "product" in receipt
        assert receipt["source"] == binding(files[f"lean/project/{module}.lean"])
        assert receipt["log"] == binding(files[f"lean/logs/{label}.log"])
    controls = read("lean/control-binding.json")
    original_step = declaration(mounted, b"admit.graph.evaluation_order_loop3_loop0.body")
    assert binding(original_step) == controls["emitted_step"]
    rebound = original_step.replace(b"def admit.graph.evaluation_order_loop3_loop0.body", b"noncomputable def reboundGraphReadyStep", 1)
    positive = files["lean/project/ReboundOriginalReadyStep.lean"]
    assert positive.count(rebound) == 1
    mutations = {
        "ReboundWrongReadyThreshold": (b"if c1 = 0#usize", b"if c1 = 1#usize", b"lowered ="),
        "ReboundDropsReadyName": (b"ok (cont (iter1, remaining1, ready1))", b"ok (cont (iter1, remaining1, if False then ready1 else ready))", b"query = vertex"),
    }
    assert set(controls["variants"]) == {"ReboundOriginalReadyStep", *mutations}
    for name, result in controls["variants"].items():
        product = files[f"lean/project/{name}.lean"]
        receipt = read(f"lean/logs/control-{name}.json")
        log = files[f"lean/logs/control-{name}.log"]
        assert receipt["source"] == binding(product) == result["source"]
        assert receipt["log"] == binding(log)
        assert receipt["exit"] == result["expected_exit"] == int(name in mutations)
        if name in mutations:
            before, after, required = mutations[name]
            assert rebound.count(before) == 1 and product == positive.replace(rebound, rebound.replace(before, after))
            assert required in log and b"unknownIdentifier" not in log and b"error: Type mismatch" in log
    for suffix, code, message in (("fresh-kernel", 0, b"Fresh default kernel accepted 6 roots"),
            ("substituted-proof", 1, b"declaration type mismatch, 'NativeGraphToOrdinaryRegistry.exactRegistry'")):
        label = f"lean/logs/graph-registry-{suffix}"
        receipt = read(label + ".json")
        log = files[label + ".log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and message in log

    comparison = read("native/comparison.json")
    assert comparison["trial_tree"] == accepted["registry"] and comparison["release"] == "ae316a7ae4d1e1a6d19cdbce369498aabdff9095"
    assert comparison["trial_binary"] != comparison["release_binary"]
    observations = files["native/release.jsonl"]
    assert comparison["outcomes"] == binding(observations)
    cases = read("native/corpus.json")
    expected = read("native/expected.json")
    seen = set()
    totals = Counter()
    for row in map(json.loads, observations.splitlines()):
        case = row["path"]
        assert case not in seen
        seen.add(case)
        wanted = expected[case]
        for form in ("text_admission", "wire_admission"):
            observation = row[form]
            report = json.loads(observation["report"])
            assert all(report[key] == value for key, value in wanted.items())
            assert report["ok"] == (observation["module_debug"] is not None) == (not wanted["errors"])
        totals[wanted["errors"][0]["code"] if wanted["errors"] else "accepted"] += 1
    assert seen == expected.keys() == {case["path"] for case in cases}
    assert len(seen) == len(cases) == comparison["cases"] == 84
    assert dict(totals) == comparison["counts"] == {"accepted": 60, "UNKNOWN_DERIVED": 6, "CYCLE": 18}

    exhaustive = read("native/three-vertex-comparison.json")
    assert all(exhaustive[key] == comparison[key] for key in ("release", "trial_tree"))
    assert exhaustive["inputs"] == binding(files["native/three-vertex-corpus.json"])
    records = files["native/three-vertex-release.jsonl"]
    assert binding(records) == exhaustive["release_outcomes"] == exhaustive["trial_outcomes"]
    numbered = {case["path"]: json.loads(case["text"]) for case in read("native/three-vertex-corpus.json")}
    assert set(numbered) == {f"three-vertex/{mask:03d}" for mask in range(512)}
    seen = set()
    totals = Counter()
    keys = ["a", "b", "c"]
    for row in map(json.loads, records.splitlines()):
        key = row["path"]
        assert key not in seen
        seen.add(key)
        mask = int(key.split("/")[1])
        expected = {name: {dep for column, dep in enumerate(keys) if mask & (1 << (3*index + column))}
                    for index, name in enumerate(keys)}
        wire = numbered[key]
        supplied = {}
        locs = {}
        for item in wire["derived"]:
            body = item["body"]
            supplied[item["name"]] = {node["name"] for node in body["args"]} if body["op"] == "and" else (
                {body["name"]} if body["op"] == "derived" else set())
            locs[item["name"]] = item["loc"]
        assert supplied == expected
        prefix = []
        for _ in keys:
            ready = [name for name in keys if name not in prefix and supplied[name] <= set(prefix)]
            if ready:
                prefix.append(min(ready))
        for form in ("text_admission", "wire_admission"):
            report = json.loads(row[form]["report"])
            if len(prefix) == len(keys):
                assert report["ok"] and report["evaluation_order"] == prefix and report["errors"] == []
            else:
                assert not report["ok"] and report["evaluation_order"] == [] and report["errors"]
                for error in report["errors"]:
                    assert error["code"] == "CYCLE"
                    path = error["message"].removeprefix("derived values form a cycle: ").split(" → ")
                    assert len(path) >= 2 and path[0] == path[-1]
                    assert all(rhs in supplied[lhs] for lhs, rhs in zip(path, path[1:]))
                    assert error["loc"] == locs[path[0]] and error["related_locs"] == [locs[name] for name in path[:-1]]
        totals["acyclic" if len(prefix) == len(keys) else "cyclic"] += 1
    assert seen == numbered.keys() and dict(totals) == exhaustive["counts"] == {"acyclic": 25, "cyclic": 487}
    return len(files)


if __name__ == "__main__":
    print(f"Verified {verify(Path(__file__).absolute().parent)} archive entries, six fresh proof roots and 596 public cases.")
