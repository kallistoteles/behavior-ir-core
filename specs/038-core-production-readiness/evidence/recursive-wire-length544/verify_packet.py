"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
import lzma
from pathlib import Path
import re
import tarfile

FORMAT = "core038.recursive-wire-length544.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage544.tar.xz.part{slot:02d}"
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

    def json_file(path):
        return json.loads(files[path])

    root = "crates/behavior-core/src/wire.rs"
    trial = json_file("subject.json")
    scope = json_file("scope.json")
    result = json_file("result.json")
    receipt = json_file("WirePath544-receipt.json")
    raw = files["WirePath544.llbc"]
    assert binding(raw) == result["ir"] == receipt["intermediate"]
    assert scope["trial"] == result["trial"] == trial and result["exit"] == 0
    assert receipt["input_tree"] == trial["tree"] and receipt["exit"] == 0
    ir = json.loads(raw)
    assert not ir["has_errors"]
    translation = ir["translated"]
    options = translation["options"]
    assert options["start_from"] == ["crate::wire::checked_wire_lengths"]
    assert options["opaque"] == ["crate::wire::array_child_wire_path", "crate::wire::object_child_wire_path"]
    assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    [source] = [row for row in translation["files"] if row and row["crate_name"] == "behavior_core"
                and row["name"].get("Local") == root]
    exact = files["wire.rs"]
    assert exact == source["contents"].encode()
    assert binding(exact) == scope["exact_source"]["binding"] == trial["source"]["binding"]
    assert hashlib.sha1(f"blob {len(exact)}\0".encode() + exact).hexdigest() == trial["source"]["blob"]
    for name in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        raw_name = name + ("_Template" if name.endswith("External") else "") + ".lean"
        original = files["generated/" + raw_name]
        assert binding(original) == result["products"][raw_name]
        mounted = json_file(f"lean/logs/{name}-with-loop-law.json")
        altered = files[f"lean/project/DirectWirePath544/{name}.lean"]
        assert mounted["exit"] == 0 and mounted["source"] == binding(altered)
        if name == "Funs":
            assert original.replace(b"public import Aeneas\n", b"public import Aeneas\npublic import WireLoopMonotonicity\n") == altered
            assert b"axiom " not in altered and b"sorry" not in altered

    native = json_file("native/native-result.json")
    profile = json_file("native/profile-result.json")
    assert native["subject"] == profile["trial"] == trial
    assert native["graphs"] == 65536 and native["graph_run"]["exit"] == 0
    assert sum(row["cases"] for row in native["matrices"].values()) == 1752
    assert all(row["run"]["exit"] == 0 for row in native["matrices"].values())
    assert profile["native"]["stage543"]["observation"] == profile["native"]["stage544"]["observation"]
    assert len(profile["native"]["stage544"]["observation"]) == 5
    order = json_file("order/result.json")
    assert order["subject"] == trial and order["run"]["exit"] == 0
    assert "preserve_order" not in order["serde_features"]
    assert binding(files["order/checked_walks.rs"]) == order["combined_snippets"]
    order_log = files["order/receipts/ordered-failures.json"]
    assert binding(order_log) == order["run"]["log"]
    statistics = order["observation"]
    assert json.loads(order_log) == statistics
    assert statistics["bounded_comparisons"] == statistics["accepted"] + statistics["refused"] == 27378
    assert statistics["refused"] == 10374
    assert statistics["values"] == statistics["native_limit_comparisons"] == 1521
    assert statistics["reverse_key_order_divergences"] == 1320
    assert statistics["child_before_key_divergences"] == 1400
    assert statistics["exact_paths"] == [
        "$[0]", "$.å[9][10]", "$.例[18446744073709551615]", "$.",
        "$.𐍈.å.[0]", '$.a\n"\\b',
    ]

    for name, code, marker in (
        ("boundary-fresh-replay", 0, b"Fresh default kernel accepted 6 roots"),
        ("boundary-rejected-replay", 1, b"declaration type mismatch"),
        ("rebound-traversal-control", 1, b"checked_wire_lengths childValue path"),
    ):
        receipt = json_file("lean/logs/" + name + ".json")
        log = files["lean/logs/" + name + ".log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    control = json_file("lean/child-path-control.json")
    emitted = files["lean/project/DirectWirePath544/Funs.lean"]
    assert control["emitted_source"] == binding(emitted)
    assert emitted.count(control["before"].encode()) == 1
    assert emitted.replace(control["before"].encode(), control["after"].encode()) == files["lean/project/ReboundWirePath.lean"]
    assert (folder / "wire-path.patch").read_bytes() == files["wire-profile.patch"]
    return {"tree": trial["tree"], "native_reports": 67293, "lean_roots": 6, **statistics}


if __name__ == "__main__":
    import sys

    print(json.dumps(verify(Path(sys.argv[1]))))
