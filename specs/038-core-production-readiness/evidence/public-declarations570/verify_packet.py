"""Verify the source and proofs for public declaration admission."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.public-declarations570.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage570.tar.xz.part{slot:02d}"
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
            assert member.isfile() and member.name not in files and member.size <= 20 * 1024**2
            files[member.name] = data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files



def verify(folder):
    files = load_bytes(folder)

    def load(name):
        return json.loads(files[name])

    scope = load("scope.json")
    result = load("result.json")
    subject = load("subject.json")
    extraction = load("ModuleThroughEntities570-receipt.json")
    assert result["trial"] == scope["trial"] == subject
    assert subject["tree"] == extraction["input_tree"] == "d5700c0ecc138a5844cc7483d35c69566b473240"
    assert subject["commit"] == "a8f819ba25fdcc51dea9aab088058f0d146498bd"
    assert result["exit"] == extraction["exit"] == 0 and extraction["stop"] is None
    ir = files["DirectModuleThroughEntities570.llbc"]
    assert binding(ir) == result["ir"] == extraction["intermediate"]
    assert scope["start_from"] == ["crate::admit::admit", "crate::admit::validate_command_wire_limits"]
    translated = json.loads(ir)["translated"]
    assert translated["options"]["start_from"] == scope["start_from"]
    assert translated["options"]["opaque"] == scope["opaque"]
    for path, bounds in scope["exact_sources"].items():
        [row] = [row for row in translated["files"] if row and row["crate_name"] == "behavior_core"
                 and row["name"].get("Local") == path]
        assert binding(row["contents"].encode()) == bounds["binding"]
    own = {"crate::wire::decode_module_" + name for name in ("commands", "enums", "nominals", "entities")}
    assert own.isdisjoint(scope["opaque"])
    for name, pair in load("lean/mount.json").items():
        raw = name + ("_Template" if name.endswith("External") else "") + ".lean"
        assert pair["original"] == result["products"][raw] == binding(files["generated/" + raw])
        mounted = "lean/project/DirectModuleThroughEntities570/" + name + ".lean"
        assert pair["mounted"] == binding(files[mounted])
    roots = load("lean/public-axioms.json")
    assert set(roots) == {
        "DeclarationFields.sameFieldDecoder", "DeclarationFields.exactCommandField", "DeclarationFields.exactEntityField",
        "DeclarationLists.exact", "CommandDeclarations.sameEntry", "CommandDeclarations.exact",
        "EntityDeclarations.exact", "EntityPrefix.afterVersion", "EntityPrefix.afterCommands",
        "EntityPrefix.afterEnums", "EntityPrefix.afterNominals", "BoundedDeclarationBody.exact",
        "PublicDeclarationDecoder.publicExact",
    }
    axioms = set().union(*map(set, roots.values()))
    assert axioms.isdisjoint({"sorryAx", "wire.Obj.get", "wire.Obj.new", "wire.decode_module_body", "wire.decode_module",
                              *{key.replace("crate::wire::", "wire.") for key in own}})
    for name, code, marker in (
        ("entity-declarations-fresh-replay", 0, b"Fresh default kernel accepted 6 roots"),
        ("entity-declarations-invalid-proof", 1, b"declaration type mismatch, 'EntityDeclarations.exact'"),
        ("entity-declarations-mutated-key", 1, b"members"),
        ("public-declarations-fresh-replay", 0, b"Fresh default kernel accepted 13 roots"),
        ("public-declarations-invalid-proof", 1, b"declaration type mismatch, 'PublicDeclarationDecoder.publicExact'"),
        ("public-declarations-unverified-body", 1, b"CheckedEntityRoute.publicExact"),
    ):
        receipt = load(f"lean/logs/{name}.json")
        log = files[f"lean/logs/{name}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    replayed = {line.removeprefix("Declared axiom in closure ")
                for line in files["lean/logs/public-declarations-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms
    native = load("native/result.json")
    assert native["subjects"]["candidate"]["subject"] == subject
    assert native["cases"] == 65 and native["exact_first_refusals"] == 55
    assert files["native/baseline.jsonl"] == files["native/candidate.jsonl"]
    assert len(files["native/candidate.jsonl"].splitlines()) == 65
    assert native["corpus"] == binding(files["native/entities.json"])
    original = load("original-native.json")
    assert original["subject"] == subject and original["graphs"] == 65536
    assert sum(value["cases"] for value in original["matrices"].values()) == 1752
    print("Verified the exact declaration source, 13 proof roots and 65 focused native comparisons.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
