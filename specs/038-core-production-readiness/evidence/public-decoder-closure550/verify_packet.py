"""Verify the source bindings and composed proof receipts for stage 550."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.public-decoder-closure550.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage550.tar.xz.part{slot:02d}"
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

    def record(name):
        return json.loads(files[name])

    subject = record("subject.json")
    result = record("result.json")
    scope = record("scope.json")
    receipt = record("ModuleWithScopedClosure550-receipt.json")
    raw_ir = files["ModuleWithScopedClosure550.llbc"]
    assert subject["tree"] == "4d83d67745aee32bc76a52f053634beb4f5ae5f1"
    assert scope["trial"] == result["trial"] == subject and result["exit"] == 0
    assert receipt["input_tree"] == subject["tree"] and receipt["exit"] == 0
    assert binding(raw_ir) == result["ir"] == receipt["intermediate"]
    ir = json.loads(raw_ir)
    assert not ir["has_errors"]
    translation = ir["translated"]
    options = translation["options"]
    assert options["start_from"] == ["crate::admit::admit", "crate::admit::validate_command_wire_limits"]
    assert options["opaque"] == scope["opaque"]
    assert "crate::admit::validate_wire_profile" in options["opaque"]
    for symbol in ("crate::wire::_::finish", "crate::wire::decode_module_read_block", "crate::wire::fail"):
        assert symbol not in options["opaque"]
    assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    prior = record("prior/remote-readback.json")
    assert prior["commit"] == "b530c5f425e7b7903e313762ee3c1d3bb27350da"
    prior_index = record("prior/archive-index.json")
    for location in ("crates/behavior-core/src/admit/mod.rs", "crates/behavior-core/src/wire.rs"):
        name = "rust/" + location
        [source] = [row for row in translation["files"]
                    if row and row["crate_name"] == "behavior_core" and row["name"].get("Local") == location]
        raw = files[name]
        assert raw == source["contents"].encode()
        pin = scope["exact_sources"][location]
        assert binding(raw) == pin["binding"]
        assert hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == pin["blob"]
        if name in prior_index["files"]:
            assert prior_index["files"][name] == binding(raw)
    for product, digest in result["products"].items():
        assert digest == binding(files["generated/" + product])
    functions = files["generated/Funs.lean"]
    for symbol in (b"wire.Obj.finish", b"wire.decode_module_read_block", b"wire.fail", b"admit.validate_command_wire_limits"):
        assert b"def " + symbol + b"\n" in functions
    assert b"axiom admit.validate_wire_profile" in files["generated/FunsExternal_Template.lean"]

    mounted = record("lean/mount.json")
    for module in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        compiled = record(f"lean/logs/{module}-escaped-diagnostic.json")
        artifact = f"lean/project/DirectModuleWithScopedClosure550/{module}.lean"
        assert compiled["exit"] == 0
        assert compiled["source"] == binding(files[artifact]) == mounted[module]["mounted"]
    for module, label in (
        ("ObjectClosure", "ObjectClosure-diagnostic"),
        ("ModuleAssembly", "ModuleAssembly"),
        ("DecoderWithReads", "DecoderWithReads"),
        ("DecoderWithClosure", "DecoderWithClosure-controls"),
        ("DecoderWithClosureChecks", "DecoderWithClosureChecks"),
    ):
        compiled = record(f"lean/logs/{label}.json")
        assert compiled["exit"] == 0 and compiled["source"] == binding(files[f"lean/project/{module}.lean"])
    axioms = record("lean/axioms.json")
    assert len(axioms) == 7
    public = set(axioms["DecoderWithClosure.publicExact"])
    assert {"wire.Obj.finish", "wire.decode_module_body", "wire.decode_module_read_block", "wire.fail"}.isdisjoint(public)
    assert {"admit.validate_wire_profile", "wire.decode_module_reads", "serde_json.map.MapStringValue.keys"} <= public
    for label, code, message in (
        ("closure-fresh-replay", 0, b"Fresh default kernel accepted 7 roots"),
        ("closure-rejected-replay", 1, b"declaration type mismatch, 'DecoderWithClosure.publicExact'"),
    ):
        receipt = record(f"lean/logs/{label}.json")
        log = files[f"lean/logs/{label}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and message in log

    quality = record("quality/snapshot.json")
    assert record("quality/subject.json") == subject
    assert record("quality/profile.json")["candidate_tree"] == subject["tree"]
    assert quality["tree"] == subject["tree"] and quality["log"] == binding(files["quality/canonical.log"])
    resident = record("quality/resident/profile.json")
    contract = record("quality/resident/performance-contract.json")
    assert resident["candidate"] == subject["commit"] and resident["runtime_tree"] == subject["tree"]
    assert contract["statistics"]["p95_limit_ns"] == resident["targets_ns"]["p95"] == 65_000_000
    print("Verified the exact public decoder, lowered object closure boundary and seven fresh-kernel roots.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
