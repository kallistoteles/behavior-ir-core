"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
import lzma
from pathlib import Path
import re
import tarfile

FORMAT = "core038.cycle-completeness536.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage536.tar.xz.part{slot:02d}"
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


TRIAL = "c2a81437f625787a1a4020986b07919d5efe6ead"
RELEASE = "6380aa7156439f62404ac45faeab2ddeb52e4929"
GRAPH = "crates/behavior-core/src/admit/graph.rs"
KEYS = "abcd"


def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def definition(text, symbol):
    result, = re.findall(r"^.*\bdef\s+" + re.escape(symbol) + r"(?=[ \n])[^\n]*[\s\S]*?"
        r"(?=\n\n(?:/--|end|mutual|@\[)|\Z)", text, re.MULTILINE)
    return result


def tokens(code):
    return re.findall(r'"(?:[^"\\]|\\.)*"|[\w.$]+|[^\s]', code)

def verify_graph(mask, report):
    row_edges = [(mask >> (4 * start)) & 15 for start in range(4)]
    reachable = row_edges.copy()
    for middle in range(4):
        for start in range(4):
            if (reachable[start] >> middle) & 1:
                reachable[start] |= reachable[middle]
    cycle = any((row >> start) & 1 for start, row in enumerate(reachable))
    assert report["ok"] is not cycle, mask
    if not cycle:
        pending = 15
        order = []
        while pending:
            node = next(key for key in range(4) if (pending >> key) & 1 and not (row_edges[key] & pending))
            pending &= ~(1 << node)
            order.append(KEYS[node])
        assert report["evaluation_order"] == order and not report["errors"], mask
        assert report["items"].keys() == {"derived:" + key for key in KEYS}, mask
        return

    assert not report["evaluation_order"] and not report["items"] and report["errors"], mask
    covered = set()
    for error in report["errors"]:
        assert error["code"] == "CYCLE", mask
        heading = "derived values form a cycle: "
        assert error["message"].startswith(heading), mask
        indices = [KEYS.index(key) for key in error["message"][len(heading):].split(" → ")]
        assert len(indices) >= 2 and indices[0] == indices[-1], mask
        vertices = indices[:-1]
        assert len(set(vertices)) == len(vertices) and not covered.intersection(vertices), mask
        assert indices[0] == min(vertices), mask
        covered.update(vertices)
        assert all((row_edges[start] >> end) & 1 for start, end in zip(indices[:-1], indices[1:], strict=True)), mask
        locs = [{"file": "derived.ir", "line": 11 + node} for node in vertices]
        assert error["loc"] == locs[0] and error["related_locs"] == locs, mask


def verify(folder):
    files = load_bytes(folder)

    def read(name):
        return json.loads(files[name])

    receipt = read("lean/cycle-search-source-binding.json")
    translated = read("source/result.json")
    acquired = read("source/CycleSearch536-receipt.json")
    source = files["source/graph.rs"]
    ir = files["source/DirectCycleSearch536.llbc"]
    emitted = files["source/Funs.lean"]
    assert receipt["tree"] == acquired["input_tree"] == translated["trial"]["tree"] == TRIAL
    assert receipt["source"] == {"path": GRAPH, "blob": git_blob(source), "binding": binding(source)}
    assert receipt["source"]["blob"] == "f51e0f94cbd8285097bd4368ae92bed354099259"
    assert git_blob(files["source/release-graph.rs"]) == "d00f037f1e6ad1fa21f9b3060d4b91e24b1f7652"
    assert acquired["exit"] == translated["exit"] == 0
    assert acquired["intermediate"] == receipt["intermediate"] == translated["ir"] == binding(ir)
    translated_ir = json.loads(ir)
    assert not translated_ir["has_errors"] and translated_ir["translated"]["options"]["opaque"] == []
    [embedded] = [row for row in translated_ir["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                  and row["name"].get("Local") == GRAPH]
    assert embedded["contents"].encode() == source
    assert binding(emitted) == receipt["emitted"] == translated["products"]["Funs.lean"]
    assert len(receipt["definitions"]) == 11
    for name, expected in receipt["definitions"].items():
        generated = definition(emitted.decode(), name)
        assert binding(generated.encode()) == expected
        for earlier in ("source/stage521-Funs.lean", "lean/project/NativeGraphAlongsideRegistry.lean"):
            assert tokens(generated) == tokens(definition(files[earlier].decode(), name)), name

    direct = read("source/direct-binding.json")
    direct_trial = read("source/stage521-result.json")
    assert direct_trial["trial"]["tree"] == "6580a2f66afa8531d7e629046826531ab54c6ab3"
    assert binding(files["source/stage521-graph.rs"]) == binding(source)
    assert binding(files["source/stage521-Funs.lean"]) == direct["emitted"] == direct_trial["products"]["Funs.lean"]
    assert binding(files["lean/project/DirectCycleGenerated.lean"]) == direct["compiled_module"]

    for name, label in read("lean/module-receipts.json").items():
        entry = read(f"lean/logs/{label}.json")
        assert entry["exit"] == 0 and entry["source"] == binding(files[f"lean/project/{name}.lean"])
        assert entry["log"] == binding(files[f"lean/logs/{label}.log"])
    controls = read("lean/cycle-controls.json")
    assert set(controls) == {"CycleDropsWork", "CycleSkipsStart"}
    for stem, item in controls.items():
        assert item["source"] == binding(emitted) and item["from"].encode() in emitted
        mutant = files[f"lean/project/{stem}.lean"]
        assert item["to"].encode() in mutant and item["mutant"] == binding(mutant)
        rejection = read(f"lean/logs/{stem}Proof.json")
        log = files[f"lean/logs/{stem}Proof.log"]
        assert rejection["exit"] == 1 and rejection["log"] == binding(log) and b"error:" in log
        assert b"unknownIdentifier" not in log and b"has already been declared" not in log
        assert rejection["source"] == binding(files[f"lean/project/{stem}Proof.lean"])
    for label, status, marker in (
        ("cycle-fresh-replay", 0, b"Fresh default kernel accepted 10 roots"),
        ("cycle-rejected-replay", 1, b"declaration type mismatch, 'CompleteSourceDependencyOrder.exact'"),
    ):
        replay = read(f"lean/logs/{label}.json")
        output = files[f"lean/logs/{label}.log"]
        assert replay["exit"] == status and replay["log"] == binding(output) and marker in output

    native = read("native/public-cycle-comparison.json")
    assert native["subject"] == translated["trial"] and native["release_tree"] == RELEASE
    assert native["harness"] == binding(files["native/public_cycle_cases.rs"])
    release, candidate = native["arms"]["release"], native["arms"]["candidate"]
    assert release["binary"] != candidate["binary"]
    decoder = lzma.LZMADecompressor(memlimit=32 * 1024**2)
    reports = decoder.decompress(files["native/public-cycles.jsonl.xz"], max_length=32 * 1024**2)
    assert decoder.eof and not decoder.unused_data
    assert release["run"]["exit"] == candidate["run"]["exit"] == 0
    assert release["run"]["log"] == candidate["run"]["log"] == binding(reports)
    assert native["graphs"] == 65536
    acyclic = 0
    mask = -1
    for mask, line in enumerate(io.BytesIO(reports)):
        report = json.loads(line)
        verify_graph(mask, report)
        acyclic += report["ok"]
    assert mask + 1 == native["graphs"] and acyclic == native["acyclic"] == 543
    assert native["cyclic"] == 64993
    return len(files)


if __name__ == "__main__":
    import sys
    print(f"Verified {verify(Path(sys.argv[1]))} archive members and 65,536 graph reports")
