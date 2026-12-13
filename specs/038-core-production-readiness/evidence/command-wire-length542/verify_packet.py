"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
import lzma
from pathlib import Path
import re
import tarfile

FORMAT = "core038.command-wire-length542.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage542.tar.xz.part{slot:02d}"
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

    route_root = "command-route/"
    numerical_root = "wire-length/"
    loop_root = "wire-loop/"
    cases = (
        (route_root, "CommandWireRoute542", "crates/behavior-core/src/admit/mod.rs",
         "crate::admit::admit_wire", 0),
        (numerical_root, "WireLength542", "crates/behavior-core/src/wire.rs",
         "crate::wire::checked_wire_lengths", 1),
        (loop_root, "WireLengthLoops542", "crates/behavior-core/src/wire.rs",
         "crate::wire::checked_wire_lengths", 2),
    )
    for base, label, source_name, owner, expected in cases:
        trial = json_file(base + "subject.json")
        scope = json_file(base + "scope.json")
        result = json_file(base + "result.json")
        receipt = json_file(base + label + "-receipt.json")
        raw = files[base + label + ".llbc"]
        assert binding(raw) == result["ir"] == receipt["intermediate"]
        assert scope["trial"] == result["trial"] == trial and result["exit"] == expected
        assert receipt["input_tree"] == trial["tree"] and receipt["exit"] == 0
        ir = json.loads(raw)
        assert not ir["has_errors"]
        translation = ir["translated"]
        options = translation["options"]
        assert options["start_from"] == [owner] and options["opaque"] == scope["opaque"]
        assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
        [source] = [row for row in translation["files"] if row and row["crate_name"] == "behavior_core"
                    and row["name"].get("Local") == source_name]
        exact = files[base + source_name.split("/")[-1]]
        assert exact == source["contents"].encode()
        assert binding(exact) == scope["exact_source"]["binding"]
        assert hashlib.sha1(f"blob {len(exact)}\0".encode() + exact).hexdigest() == scope["exact_source"]["blob"]
        if base != loop_root:
            for name in ("TypesExternal", "Types", "FunsExternal", "Funs"):
                raw_name = name + ("_Template" if name.endswith("External") else "") + ".lean"
                assert binding(files[base + "generated/" + raw_name]) == result["products"][raw_name]
                mounted = json_file(base + f"lean/logs/{name}-mounted.json")
                assert mounted["exit"] == 0
                assert mounted["source"] == binding(files[base + f"lean/project/Direct{label}/{name}.lean"])
    route = json_file(route_root + "subject.json")
    numerical = json_file(numerical_root + "subject.json")
    loop = json_file(loop_root + "subject.json")
    assert route["base_tree"] == numerical["tree"] and loop["base_tree"] == route["tree"]
    assert b"Early returns inside of loops are not supported yet" in files[numerical_root + "DirectWireLength542.stdout"]
    assert b"aeneas/llbc/ValuesUtils.ml" in files[loop_root + "DirectWireLengthLoops542.stdout"]
    compiled = json_file(route_root + "native/native-result.json")
    assert compiled["subject"] == route and compiled["graphs"] == 65536
    assert compiled["graph_run"]["exit"] == 0
    assert sum(value["cases"] for value in compiled["matrices"].values()) == 1752
    assert all(value["run"]["exit"] == 0 for value in compiled["matrices"].values())
    profile = json_file(route_root + "native/profile-result.json")
    assert profile["trial"] == route
    assert profile["native"]["stage541"]["observation"] == profile["native"]["stage542"]["observation"]
    assert len(profile["native"]["stage542"]["observation"]) == 5

    for base, roots, mutant, text in (
        (route_root, 4, "ReboundCommandProof", b"$.commands"),
        (numerical_root, 3, "ReboundMaximumProof", b"ENCODING_LIMIT: length exceeds u32"),
    ):
        for label, outcome, marker in (
            ("boundary-fresh-replay", 0, f"Fresh default kernel accepted {roots} roots".encode()),
            ("boundary-rejected-replay", 1, b"declaration type mismatch"),
            (mutant, 1, text),
        ):
            where = base + f"lean/logs/{label}"
            receipt = json_file(where + ".json")
            log = files[where + ".log"]
            assert receipt["exit"] == outcome and receipt["log"] == binding(log) and marker in log

    assert (folder / "command-serializer.patch").read_bytes() == files[route_root + "wire-profile.patch"]
    return {"route_tree": route["tree"], "native_reports": 67293,
            "route_roots": 4, "numeric_roots": 3, "recursive_loop_translation": [1, 2]}


if __name__ == "__main__":
    import sys

    print(json.dumps(verify(Path(sys.argv[1]))))
