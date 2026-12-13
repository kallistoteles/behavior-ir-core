"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
import lzma
from pathlib import Path
import re
import tarfile

FORMAT = "core038.release-graph537.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage537.tar.xz.part{slot:02d}"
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

    subject = read("subject.json")
    assert subject["base"] == "ae316a7ae4d1e1a6d19cdbce369498aabdff9095"
    assert subject["base_tree"] == "6380aa7156439f62404ac45faeab2ddeb52e4929"
    assert subject["tree"] == "4e4d08f01c3e906771434fac7e30c6c6325212ba"
    assert subject["proof_commit"] == "494959390734859ffded850ffa71a32f953d8d2b"
    graph = "crates/behavior-core/src/admit/graph.rs"
    assert subject["paths"] == [graph] and subject["base_files_verified"] == 1683
    assert subject["baseline_graph"] == git_blob(files["source/base-graph.rs"])
    current = files["source/graph.rs"]
    assert subject["candidate_graph"] == {"path": graph, "blob": git_blob(current), "binding": binding(current)}
    assert (folder / "graph-source.patch").read_bytes() == files["source/graph-source.patch"]
    assert re.findall(rb"^diff --git a/(\S+) b/(\S+)$", files["source/graph-source.patch"], re.M) == [
        (graph.encode(), graph.encode())]

    acquired = read("source/ReleaseGraph537-receipt.json")
    translated = read("source/result.json")
    tied = read("source/release-source-binding.json")
    assert translated["trial"] == tied["release"] == subject and acquired["input_tree"] == subject["tree"]
    assert acquired["exit"] == translated["exit"] == 0
    assert tied["checked_proof"] == subject["proof_commit"]
    intermediate = files["source/DirectReleaseGraph537.llbc"]
    assert acquired["intermediate"] == translated["ir"] == tied["ir"] == binding(intermediate)
    ir = json.loads(intermediate)
    assert not ir["has_errors"] and not ir["translated"]["options"]["opaque"]
    [source] = [row for row in ir["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                and row["name"].get("Local") == graph]
    assert source["contents"].encode() == current
    actual = files["source/current/Funs.lean"]
    checked = files["source/checked/Funs.lean"]
    assert binding(actual) == tied["emitted"] == translated["products"]["Funs.lean"]
    assert binding(checked) == tied["checked_emitted"] == read("source/checked/result.json")["products"]["Funs.lean"]
    assert len(tied["definitions"]) == 30
    for name, pins in tied["definitions"].items():
        emitted = definition(actual.decode(), name)
        previous = definition(checked.decode(), name)
        assert tokens(emitted) == tokens(previous), name
        assert pins == {"current": binding(emitted.encode()), "checked": binding(previous.encode())}
    def boundary_tokens(raw):
        text = raw.decode().replace("DirectReleaseGraph537", "DirectCycle521")
        return tokens(re.sub(r"/-.*?-/", "", text, flags=re.S))
    assert set(tied["boundary_files"]) == {"Types.lean", "TypesExternal_Template.lean", "FunsExternal_Template.lean"}
    for name, pins in tied["boundary_files"].items():
        a = files[f"source/current/{name}"]
        b = files[f"source/checked/{name}"]
        assert pins == {"current": binding(a), "checked": binding(b)}
        assert boundary_tokens(a) == boundary_tokens(b), name
    for name, code, marker in (
        ("proof", 0, b"Fresh default kernel accepted 10 roots"),
        ("wrong_proof", 1, b"declaration type mismatch, 'CompleteSourceDependencyOrder.exact'"),
    ):
        result = read(f"proof/{name}.json")
        assert result["status"] == "finished" and result["exit"] == code and result["stop"] is None
        assert marker in files[f"proof/{name}.log"]

    native = read("native/native-result.json")
    assert native["subject"] == subject and native["build"]["exit"] == 0
    assert native["build"]["log"] == binding(files["native/locked-release-build.log"])
    original = read("native/public-cycle-comparison.json")
    assert (native["graphs"], original["graphs"]) == (65536, 65536)
    assert native["graph_binary"] not in [arm["binary"] for arm in original["arms"].values()]
    oracle = lzma.LZMADecompressor(memlimit=32 * 1024**2)
    reports = oracle.decompress(files["native/graph-reports.jsonl.xz"], max_length=32 * 1024**2)
    assert oracle.eof and not oracle.unused_data
    assert native["graph_run"]["exit"] == 0
    assert native["graph_run"]["log"] == original["arms"]["release"]["run"]["log"] == binding(reports)
    accepted = 0
    mask = -1
    for mask, line in enumerate(io.BytesIO(reports)):
        report = json.loads(line)
        verify_graph(mask, report)
        accepted += report["ok"]
    assert mask + 1 == 65536 and accepted == 543
    assert len(native["matrices"]) == 14
    count = 0
    for label, item in native["matrices"].items():
        output = files[f"native/{label}.jsonl"]
        assert item["run"]["exit"] == 0 and item["run"]["log"] == item["baseline"] == binding(output)
        assert item["cases"] == len(output.splitlines())
        count += item["cases"]
    assert count == 1752
    return len(files)


if __name__ == "__main__":
    import sys
    print(f"Verified {verify(Path(sys.argv[1]))} archive members and 67,288 complete admission reports")
