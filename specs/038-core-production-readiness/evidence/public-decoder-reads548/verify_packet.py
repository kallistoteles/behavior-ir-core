"""Verify the source bindings and composed proof receipts for stage 548."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.public-decoder-reads548.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage548.tar.xz.part{slot:02d}"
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
    scope = record("scope.json")
    result = record("result.json")
    acquire = record("ModuleWithReads548-receipt.json")
    ir = record("ModuleWithReads548.llbc")
    assert subject["tree"] == "4d83d67745aee32bc76a52f053634beb4f5ae5f1"
    assert scope["trial"] == result["trial"] == subject and result["exit"] == 0
    assert acquire["exit"] == 0 and acquire["input_tree"] == subject["tree"]
    assert acquire["intermediate"] == result["ir"] == binding(files["ModuleWithReads548.llbc"])
    assert not ir["has_errors"]
    translation = ir["translated"]
    options = translation["options"]
    assert options["start_from"] == ["crate::admit::admit"]
    assert options["opaque"] == scope["opaque"]
    assert "crate::wire::decode_module_read_block" not in options["opaque"]
    assert "crate::wire::decode_module_reads" in options["opaque"]
    assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    prior = record("prior/remote-readback.json")
    assert prior["commit"] == "2f29cce99a5ed73edb617de5f88a463eaf6a2a76"
    prior_archive = record("prior/archive-index.json")

    for location, name in (
        ("crates/behavior-core/src/admit/mod.rs", "admit.rs"),
        ("crates/behavior-core/src/wire.rs", "wire.rs"),
    ):
        [source] = [row for row in translation["files"]
                    if row and row["crate_name"] == "behavior_core" and row["name"].get("Local") == location]
        raw = files["rust/" + location]
        assert raw == source["contents"].encode()
        pin = scope["exact_sources"][location]
        assert binding(raw) == pin["binding"] == prior_archive["files"]["module-assembly/" + name]
        assert hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == pin["blob"]

    for name, digest in result["products"].items():
        assert digest == binding(files["generated/" + name])
    assert b"def wire.decode_module_read_block\n" in files["generated/Funs.lean"]
    assert b"axiom wire.decode_module_read_block" not in files["generated/FunsExternal_Template.lean"]
    mount = record("lean/mount.json")
    for name, label in (
        ("TypesExternal", "TypesExternal-escaped-diagnostic"), ("Types", "Types-escaped-diagnostic"),
        ("FunsExternal", "FunsExternal-escaped-diagnostic"), ("Funs", "Funs-monotonicity"),
    ):
        artifact = f"lean/project/DirectModuleWithReads548/{name}.lean"
        receipt = record(f"lean/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == mount[name]["mounted"] == binding(files[artifact])

    for name, label in (
        ("ModuleAssembly", "ModuleAssembly"),
        ("ModuleAssemblyTotal", "ModuleAssemblyTotal"),
        ("ModuleReadBlock", "ModuleReadBlock"),
        ("DecoderWithReads", "DecoderWithReads-exact"),
        ("DecoderWithReadsChecks", "DecoderWithReadsChecks"),
    ):
        receipt = record(f"lean/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"lean/project/{name}.lean"])
    axioms = record("lean/axioms.json")
    assert len(axioms) == 6 and "DecoderWithReads.publicExact" in axioms
    public = set(axioms["DecoderWithReads.publicExact"])
    assert {"wire.decode_module_body", "wire.decode_module_read_block"}.isdisjoint(public)
    assert {"wire.decode_module_reads", "wire.Obj.finish", "serde_json.map.MapStringValue.get"} <= public
    for label, expected, marker in (
        ("reads-fresh-replay", 0, b"Fresh default kernel accepted 6 roots"),
        ("reads-rejected-replay", 1, b"declaration type mismatch, 'DecoderWithReads.publicExact'"),
    ):
        receipt = record(f"lean/logs/{label}.json")
        log = files[f"lean/logs/{label}.log"]
        assert receipt["exit"] == expected and receipt["log"] == binding(log) and marker in log
    quality = record("quality/snapshot.json")
    assert record("quality/subject.json") == subject
    assert record("quality/profile.json")["candidate_tree"] == subject["tree"]
    assert quality["tree"] == subject["tree"] and quality["log"] == binding(files["quality/canonical.log"])
    print("Exact public source, lowered read boundary, six fresh-kernel roots and negative control verified.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
