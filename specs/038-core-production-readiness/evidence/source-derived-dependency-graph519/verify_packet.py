"""Verify the independently published source, proof receipts and comparisons."""

from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import re
import tarfile

FORMAT = "core038.source-derived-dependency-graph519.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage519.tar.xz.part{slot:02d}"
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
    start = data.index(b"mutual\n\n/-- [behavior_core::admit::graph::references]: loop 0:")
    return data[start:data.index(b"\nend\n", start) + len(b"\nend\n")]


def verify(folder):
    files = load_bytes(folder)

    def read(path):
        return json.loads(files[path])

    graph_path = "crates/behavior-core/src/admit/graph.rs"
    trial_graph = files["source/trial-graph.rs"]
    release_graph = files["source/release-graph.rs"]
    pinned = read("source/graph-binding.json")["rust_graph"]
    for variant in ("graph", "registry"):
        assert read(f"source/{variant}-source.json")["files"][graph_path] == pinned == binding(trial_graph)
    source_result = read("source/graph-result.json")
    emitted = files["source/generated-graph.lean"]
    mounted = files["source/NativeGraphAlongsideRegistry.lean"]
    assert source_result["exit"] == 0 and source_result["products"]["Funs.lean"] == binding(emitted)
    assert binding(mounted) == read("source/graph-binding.json")["composed"]
    assert walk(emitted) == walk(mounted)
    for symbol in (b"evaluation_order_loop0.body", b"evaluation_order_loop0", b"evaluation_order_loop1.body",
                   b"evaluation_order_loop1", b"evaluation_order"):
        pattern = rb"^def admit.graph." + re.escape(symbol) + rb"\n[\s\S]*?(?=\n\n(?:/--|end behavior_core))"
        raw, = re.findall(pattern, emitted, re.MULTILINE)
        checked, = re.findall(pattern, mounted, re.MULTILINE)
        assert raw == checked

    for module, label in read("lean/module-receipts.json").items():
        log = files[f"lean/logs/{label}.log"]
        receipt = read(f"lean/logs/{label}.json")
        assert receipt["exit"] == 0 and "product" in receipt
        assert receipt["source"] == binding(files[f"lean/project/{module}.lean"]) and receipt["log"] == binding(log)
    checks = read("lean/control-binding.json")
    assert checks["emitted"] == binding(walk(emitted))
    original = walk(emitted).replace(b"admit.graph.references", b"reboundReferences")
    original = original.replace(b"@[rust_loop]\n", b"").replace(b"@[rust_loop_body]\n", b"")
    positive = files["lean/project/ReboundOriginalReferences.lean"]
    assert positive.count(original) == 1
    mutations = {
        "ReboundOmitsLambdaBody": (b"    reboundReferences body out1", b"    if False then reboundReferences body out1 else ok out1", b"if False then reboundReferences body carried"),
        "ReboundOmitsArgumentNames": (b"    ok (cont (iter1, out1))", b"    ok (cont (iter1, if False then out1 else out))", b"if False then nextOut else out"),
    }
    assert set(checks["variants"]) == {"ReboundOriginalReferences", *mutations}
    for name, result in checks["variants"].items():
        product = files[f"lean/project/{name}.lean"]
        log = files[f"lean/logs/walk-control-{name}.log"]
        receipt = read(f"lean/logs/walk-control-{name}.json")
        assert receipt["exit"] == result["expected_exit"] == int(name in mutations)
        assert receipt["source"] == binding(product) == result["source"] and receipt["log"] == binding(log)
        if name in mutations:
            before, after, required = mutations[name]
            assert original.count(before) == 1 and product == positive.replace(original, original.replace(before, after))
            assert required in log and b"unknownIdentifier" not in log
    for suffix, code, message in (("fresh-kernel", 0, b"Fresh default kernel accepted 8 roots"),
            ("substituted-proof", 1, b"declaration type mismatch, 'NativeAcyclicSourceRegistry.exactAcyclicRegistry'")):
        label = f"lean/logs/source-graph-{suffix}"
        log = files[label + ".log"]
        receipt = read(label + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and message in log

    native = read("native/comparison.json")
    assert native["release"] == "ae316a7ae4d1e1a6d19cdbce369498aabdff9095"
    assert binding(release_graph) == native["release_source"] and binding(trial_graph) == native["trial_source"]
    raw_object = b"blob " + str(len(release_graph)).encode() + b"\x00" + release_graph
    assert hashlib.sha1(raw_object).hexdigest() == "d00f037f1e6ad1fa21f9b3060d4b91e24b1f7652"
    header = b"use behavior_core::wire::{WExpr, WExprKind};\nuse std::collections::BTreeSet;\n\n"
    for kind, source in (("release", release_graph), ("trial", trial_graph)):
        start = source.index(b"pub(crate) fn references")
        end = source.index(b"/// Topological order", start)
        assert files[f"native/{kind}-scan.rs"] == header + source[start:end]
    result = files["native/references.jsonl"]
    assert native["results"]["exit"] == 0 and binding(result) == native["results"]["log"]
    assert native["linked"]["exit"] == 0 and native["linked"]["log"] == binding(files["native/scanners-reference_probe-compile.log"])
    wrappers = {"operator", "membership", "wrap", "rescale", "lambda", "strict_unwrap", "enum_map"}
    leaves = {"literal", "field", "parameter", "select", "empty_operator", "repeated_call"}
    starts = [[], ["initial"], ["inner", "initial"]]
    seen = set()
    for row in map(json.loads, result.splitlines()):
        case = tuple(row["case"].split("/"))
        assert case not in seen
        seen.add(case)
        start = starts[int(case[-1])]
        expected = set(start)
        if len(case) == 3:
            assert all(branch in wrappers for branch in case[:2])
            expected.add("inner")
            if case[0] in {"operator", "lambda"}:
                expected.add("outer_sibling")
            if case[1] in {"operator", "lambda"}:
                expected.add("inner_sibling")
        else:
            assert len(case) == 2 and case[0] in leaves
            if case[0] == "repeated_call":
                expected.add("inner")
        assert row["start"] == start and row["expected"] == row["release"] == row["trial"] == sorted(expected)
    assert len(seen) == native["cases"] == 165
    return len(files)


if __name__ == "__main__":
    print(f"Verified {verify(Path(__file__).absolute().parent)} archive entries, eight fresh proof roots and 165 native comparisons.")
