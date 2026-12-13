"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
import lzma
from pathlib import Path
import re
import tarfile

FORMAT = "core038.ordered-wire-traversal543.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage543.tar.xz.part{slot:02d}"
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
    matrix = {}
    for case, label, expected in (("wire-walk", "WireWalk543", 2),
                                  ("indexed-walk", "IndexedWireWalk543", 0)):
        directory = case + "/"
        trial = json_file(directory + "subject.json")
        scope = json_file(directory + "scope.json")
        result = json_file(directory + "result.json")
        receipt = json_file(directory + label + "-receipt.json")
        raw = files[directory + label + ".llbc"]
        assert binding(raw) == result["ir"] == receipt["intermediate"]
        assert scope["trial"] == result["trial"] == trial and result["exit"] == expected
        assert receipt["input_tree"] == trial["tree"] and receipt["exit"] == 0
        ir = json.loads(raw)
        assert not ir["has_errors"]
        translation = ir["translated"]
        options = translation["options"]
        assert options["start_from"] == ["crate::wire::checked_wire_lengths"] and options["opaque"] == []
        assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
        [source] = [row for row in translation["files"] if row and row["crate_name"] == "behavior_core"
                    and row["name"].get("Local") == root]
        exact = files[directory + "wire.rs"]
        assert exact == source["contents"].encode()
        assert binding(exact) == scope["exact_source"]["binding"] == trial["source"]["binding"]
        assert hashlib.sha1(f"blob {len(exact)}\0".encode() + exact).hexdigest() == trial["source"]["blob"]
        if expected == 2:
            report = files[directory + f"Direct{label}.stdout"]
            assert b"mixed mutually recursive definitions" in report
        else:
            assert b"Could not prove" in files[directory + "lean/logs/Funs-mounted.log"]
            for name in ("TypesExternal", "Types", "FunsExternal", "Funs"):
                raw_name = name + ("_Template" if name.endswith("External") else "") + ".lean"
                original = files[directory + "generated/" + raw_name]
                assert binding(original) == result["products"][raw_name]
                mounted = json_file(directory + f"lean/logs/{name}-with-loop-law.json")
                altered = files[directory + f"lean/project/Direct{label}/{name}.lean"]
                assert mounted["exit"] == 0 and mounted["source"] == binding(altered)
                if name == "Funs":
                    assert original.replace(b"public import Aeneas\n", b"public import Aeneas\npublic import WireLoopMonotonicity\n") == altered
                    assert b"axiom " not in altered and b"sorry" not in altered
        native = json_file(directory + "native/native-result.json")
        profile = json_file(directory + "native/profile-result.json")
        assert native["subject"] == profile["trial"] == trial
        assert native["graphs"] == 65536 and native["graph_run"]["exit"] == 0
        assert sum(row["cases"] for row in native["matrices"].values()) == 1752
        assert all(row["run"]["exit"] == 0 for row in native["matrices"].values())
        assert profile["native"]["stage542"]["observation"] == profile["native"]["stage543"]["observation"]
        assert len(profile["native"]["stage543"]["observation"]) == 5
        order = json_file(directory + "order/result.json")
        assert order["subject"] == trial and order["run"]["exit"] == 0
        assert "preserve_order" not in order["serde_features"]
        assert binding(files[directory + "order/checked_walks.rs"]) == order["combined_snippets"]
        order_log = files[directory + "order/receipts/ordered-failures.json"]
        assert binding(order_log) == order["run"]["log"]
        observations = order["observation"]
        assert json.loads(order_log) == observations
        assert observations["bounded_comparisons"] == observations["accepted"] + observations["refused"]
        assert observations["values"] == observations["native_limit_comparisons"]
        assert observations == {"accepted": 17004, "bounded_comparisons": 27378,
                                "child_before_key_divergences": 1400, "native_limit_comparisons": 1521,
                                "refused": 10374, "reverse_key_order_divergences": 1320, "values": 1521}
        matrix[case] = {"tree": trial["tree"], "native_reports": 67293, **observations}
    for path, count in (("ordered-proof/logs/", 3), ("indexed-walk/lean/logs/", 8)):
        for name, code, marker in (
            ("boundary-fresh-replay", 0, f"Fresh default kernel accepted {count} roots".encode()),
            ("boundary-rejected-replay", 1, b"declaration type mismatch"),
        ):
            receipt = json_file(path + name + ".json")
            log = files[path + name + ".log"]
            assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    assert (folder / "indexed-walk.patch").read_bytes() == files["indexed-walk/wire-profile.patch"]
    return {"trials": matrix, "roots": 11}


if __name__ == "__main__":
    import sys

    print(json.dumps(verify(Path(sys.argv[1]))))
