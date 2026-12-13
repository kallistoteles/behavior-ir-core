"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
import lzma
from pathlib import Path
import re
import tarfile

FORMAT = "core038.public-text-admission545.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage545.tar.xz.part{slot:02d}"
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

    source_paths = ("crates/behavior-core/src/admit/mod.rs", "crates/behavior-core/src/wire.rs")
    trial = json_file("subject.json")
    scope = json_file("scope.json")
    result = json_file("result.json")
    receipt = json_file("TextAdmission545-receipt.json")
    raw = files["TextAdmission545.llbc"]
    assert binding(raw) == result["ir"] == receipt["intermediate"]
    assert scope["trial"] == result["trial"] == trial and result["exit"] == 0
    assert receipt["input_tree"] == trial["tree"] and receipt["exit"] == 0
    ir = json.loads(raw)
    assert not ir["has_errors"]
    translation = ir["translated"]
    options = translation["options"]
    assert options["start_from"] == ["crate::admit::admit"]
    assert options["opaque"] == [
        "crate::wire::decode_module", "crate::admit::serialize_command_wire", "crate::admit::decode_failure",
        "crate::wire::array_child_wire_path", "crate::wire::object_child_wire_path",
        "crate::admit::graph::evaluation_order", "crate::admit::resolve::declarations",
        "crate::admit::typecheck::build_module",
    ]
    assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for source_path, archive_path in zip(source_paths, ("admit.rs", "wire.rs"), strict=True):
        [source] = [row for row in translation["files"] if row and row["crate_name"] == "behavior_core"
                    and row["name"].get("Local") == source_path]
        exact = files[archive_path]
        assert exact == source["contents"].encode()
        pin = scope["exact_sources"][source_path]
        assert binding(exact) == pin["binding"]
        assert hashlib.sha1(f"blob {len(exact)}\0".encode() + exact).hexdigest() == pin["blob"]
    for name in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        raw_name = name + ("_Template" if name.endswith("External") else "") + ".lean"
        original = files["generated/" + raw_name]
        assert binding(original) == result["products"][raw_name]
        mounted = json_file(f"lean/logs/{name}-mounted.json")
        altered = files[f"lean/project/DirectTextAdmission545/{name}.lean"]
        assert mounted["exit"] == 0 and mounted["source"] == binding(altered)
        if name == "Funs":
            assert b"public import WireLoopMonotonicity" in altered
            assert b"def wire.checked_wire_lengths\n" in altered
            assert b"def admit.admit\n" in altered
            assert b"axiom " not in altered and b"sorry" not in altered

    native = json_file("native/native-result.json")
    profile = json_file("native/profile-result.json")
    assert native["subject"] == profile["trial"] == trial
    assert native["graphs"] == 65536 and native["graph_run"]["exit"] == 0
    assert sum(row["cases"] for row in native["matrices"].values()) == 1752
    assert all(row["run"]["exit"] == 0 for row in native["matrices"].values())
    assert profile["native"]["stage544"]["observation"] == profile["native"]["stage545"]["observation"]
    assert len(profile["native"]["stage545"]["observation"]) == 5
    for name, code, marker in (
        ("boundary-fresh-replay", 0, b"Fresh default kernel accepted 6 roots"),
        ("boundary-rejected-replay", 1, b"declaration type mismatch"),
        ("ReboundTextProof", 1, b'wire.decode_module (toStr "$"'),
    ):
        receipt = json_file("lean/logs/" + name + ".json")
        log = files["lean/logs/" + name + ".log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    control = json_file("lean/text-control.json")
    emitted = files["lean/project/DirectTextAdmission545/Funs.lean"]
    assert control["emitted_source"] == binding(emitted)
    assert emitted.count(control["before"].encode()) == 1
    assert control["mutant"] == binding(files["lean/project/ReboundTextAdmission.lean"])
    assert control["after"].encode() in files["lean/project/ReboundTextAdmission.lean"]

    quality = json_file("quality/status.json")
    assert quality["subject"] == trial and quality["receipt"]["status"] == "running"
    assert quality["last_qualified_gates"] == ["cargo fmt", "clippy"]
    assert "gates: cargo test" in quality["log_prefix"] and "gates: FAILED" not in quality["log_prefix"]
    original = json_file("quality/first-receipt.json")
    assert original["status"] == "finished" and original["exit"] == 1
    assert b"gates: FAILED cargo fmt" in files["quality/first-log.txt"]
    assert (folder / "format.patch").read_bytes() == files["quality/format.patch"]
    return {"tree": trial["tree"], "native_reports": 67293, "lean_roots": 6,
            "quality_at_capture": {"passed": quality["last_qualified_gates"], "workspace_tests": "running"}}


if __name__ == "__main__":
    import sys

    print(json.dumps(verify(Path(sys.argv[1]))))
