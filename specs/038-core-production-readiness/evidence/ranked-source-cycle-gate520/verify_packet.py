"""Verify the independently published source, proof receipts and comparisons."""

from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile

FORMAT = "core038.ranked-source-cycle-gate520.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage520.tar.xz.part{slot:02d}"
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




def walk(data):
    start = data.index(b"def admit.graph.path_back_to_loop0.body\n")
    end = data.index(b"/-- [behavior_core::admit::graph::path_back_to]:\n", start)
    return data[start:end].rstrip() + b"\n"


def verify(folder):
    files = load_bytes(folder)

    def read(path):
        return json.loads(files[path])

    trial_graph = files["source/trial-graph.rs"]
    release_graph = files["source/release-graph.rs"]
    graph_binding = read("source/graph-binding.json")
    assert binding(trial_graph) == graph_binding["rust_graph"] == read("source/graph-source.json")["files"]["crates/behavior-core/src/admit/graph.rs"]
    emitted = files["source/generated-graph.lean"]
    mounted = files["source/NativeGraphAlongsideRegistry.lean"]
    result = read("source/graph-result.json")
    assert result["exit"] == 0 and result["products"]["Funs.lean"] == binding(emitted)
    assert binding(mounted) == graph_binding["composed"] and walk(emitted) == walk(mounted)
    for suffix in (b"next_dependency", b"path_back_to_loop0_loop0.body", b"path_back_to_loop0_loop0", b"path_back_to",
                   b"find_cycles_loop0_loop0.body", b"find_cycles_loop0_loop0", b"find_cycles_loop0.body",
                   b"find_cycles_loop0", b"find_cycles"):
        pattern = rb"^def admit.graph\." + re.escape(suffix) + rb"\n[\s\S]*?(?=\n\n/--)"
        raw, = re.findall(pattern, emitted, re.MULTILINE)
        checked, = re.findall(pattern, mounted, re.MULTILINE)
        assert raw == checked

    for module, label in read("lean/module-receipts.json").items():
        receipt = read(f"lean/logs/{label}.json")
        assert receipt["exit"] == 0 and "product" in receipt
        assert receipt["source"] == binding(files[f"lean/project/{module}.lean"])
        assert receipt["log"] == binding(files[f"lean/logs/{label}.log"])
    checks = read("lean/control-binding.json")
    assert checks["emitted"] == binding(walk(emitted))
    original = re.sub(rb"admit\.graph\.path_back_to_loop0(?![A-Za-z0-9_])", b"reboundCycleSearch", walk(emitted))
    original = original.replace(b"@[rust_loop]\n", b"")
    positive = files["lean/project/ReboundOriginalCycleSearch.lean"]
    assert positive.count(original) == 1
    variants = {
        "ReboundEmptyCyclePath": (b"then ok (done (some path))",
            b"then ok (done (some (if False then path else alloc.vec.Vec.new String)))", b"if False then path else alloc.vec.Vec.new String"),
        "ReboundReportsMissingEdges": (b"| none => ok (cont (stack1, seen))", b"| none => ok (done (some path))", b"validRest"),
    }
    assert checks["variants"].keys() == {"ReboundOriginalCycleSearch", *variants}
    for name, result in checks["variants"].items():
        data = files[f"lean/project/{name}.lean"]
        log = files[f"lean/logs/cycle-control-{name}.log"]
        receipt = read(f"lean/logs/cycle-control-{name}.json")
        assert receipt["exit"] == result["expected_exit"] == int(name in variants)
        assert binding(data) == receipt["source"] == result["source"] and binding(log) == receipt["log"]
        if name in variants:
            before, after, required = variants[name]
            assert original.count(before) == 1 and data == positive.replace(original, original.replace(before, after))
            assert b"error: Application type mismatch" in log and required in log and b"unknownIdentifier" not in log
    for suffix, code, message in (("fresh-kernel", 0, b"Fresh default kernel accepted 7 roots"),
            ("substituted-proof", 1, b"declaration type mismatch, 'NativeRankedSourceOrder.exactRankedRegistry'")):
        label = f"lean/logs/ranked-cycle-{suffix}"
        log = files[label + ".log"]
        receipt = read(label + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and message in log

    native = read("native/comparison.json")
    assert native["release"] == "ae316a7ae4d1e1a6d19cdbce369498aabdff9095"
    assert binding(release_graph) == native["release_source"] and binding(trial_graph) == native["trial_source"]
    object_bytes = b"blob " + str(len(release_graph)).encode() + b"\x00" + release_graph
    assert hashlib.sha1(object_bytes).hexdigest() == "d00f037f1e6ad1fa21f9b3060d4b91e24b1f7652"
    for kind, source in (("release", release_graph), ("trial", trial_graph)):
        extract = source[source.index(b"/// Each cycle once,"):]
        product = files[f"native/{kind}-search.rs"]
        start = product.index(b"/// Each cycle once,")
        end = product.index(b"\npub(super) fn observe_cycles", start)
        assert product[start:end] == extract
    native_summary = files["native/cycle-results.json"]
    assert native["results"]["exit"] == 0 and binding(native_summary) == native["results"]["log"]
    assert native["linked"]["exit"] == 0 and native["linked"]["log"] == binding(files["native/search-cycle_probe-compile.log"])
    expected = {"acyclic": 543, "cyclic": 64993, "graphs": 65536, "overlap_report": [["a", "b"]],
                "search_checks": 2097152, "search_successes": 1436160}
    assert json.loads(native_summary) == native["counts"] == expected
    return len(files)


if __name__ == "__main__":
    print(f"Verified {verify(Path(__file__).absolute().parent)} archive entries, seven proof roots and the four-vertex cycle campaign.")
