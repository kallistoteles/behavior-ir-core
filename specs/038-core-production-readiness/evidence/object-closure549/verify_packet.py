"""Verify the object closure source and proof receipts for stage 549."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.object-closure549.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage549.tar.xz.part{slot:02d}"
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
    assert subject["tree"] == "4d83d67745aee32bc76a52f053634beb4f5ae5f1"
    scope = record("scope.json")
    result = record("result.json")
    extraction = record("ObjectFinish549-receipt.json")
    assert scope["trial"] == result["trial"] == subject
    assert extraction["input_tree"] == subject["tree"] and extraction["exit"] == result["exit"] == 0
    assert binding(files["ObjectFinish549.llbc"]) == result["ir"] == extraction["intermediate"]
    ir = record("ObjectFinish549.llbc")
    assert not ir["has_errors"]
    translation = ir["translated"]
    options = translation["options"]
    assert options["start_from"] == ["crate::wire::_::finish"] and options["opaque"] == scope["opaque"]
    assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    location = "crates/behavior-core/src/wire.rs"
    [source] = [row for row in translation["files"]
                if row and row["crate_name"] == "behavior_core" and row["name"].get("Local") == location]
    raw = files["rust/" + location]
    assert source["contents"].encode() == raw and scope["exact_sources"][location]["binding"] == binding(raw)
    assert subject["source"]["blob"] == hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()
    for path, digest in result["products"].items():
        assert binding(files["generated/" + path]) == digest
    assert b"def wire.Obj.finish\n" in files["generated/Funs.lean"]
    assert b"def wire.Obj.finish_loop.body\n" in files["generated/Funs.lean"]
    mount = record("lean/mount.json")
    for module in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        receipt = record(f"lean/logs/{module}-mounted.json")
        proof_source = files[f"lean/project/DirectObjectFinish549/{module}.lean"]
        assert receipt["exit"] == 0 and receipt["source"] == mount[module]["mounted"] == binding(proof_source)
    for module in ("ObjectClosure", "ObjectClosureChecks"):
        receipt = record(f"lean/logs/{module}-mapped.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"lean/project/{module}.lean"])
    axioms = record("lean/axioms.json")
    assert set(axioms) == {"ObjectClosure.exactAllowed", "ObjectClosure.exactMappedKeys", "ObjectClosure.exactFirstRefusal"}
    assert "wire.Obj.finish" not in axioms["ObjectClosure.exactMappedKeys"]
    for label, expected, message in (
        ("closure-fresh-replay", 0, b"Fresh default kernel accepted 3 roots"),
        ("closure-rejected-replay", 1, b"declaration type mismatch, 'ObjectClosure.exactFirstRefusal'"),
    ):
        receipt = record(f"lean/logs/{label}.json")
        log = files[f"lean/logs/{label}.log"]
        assert receipt["exit"] == expected and receipt["log"] == binding(log) and message in log

    native = record("native/result.json")
    map_order = record("native/map-order.json")
    assert native["subject"] == subject and native["cases"] == 180
    verify_native(native, map_order, files)
    combined = record("combined-failure/result.json")
    assert combined["trial"] == subject and combined["exit"] == 2
    assert b"could not find the information for item 'any'" in files["combined-failure/DirectModuleWithClosure550.stdout"]
    print("Three fresh-kernel object-closure roots, rejected substitution and 180 exact native reports verified.")


def verify_native(native, map_order, files):
    assert native["fixture"] == binding(files["native/object_closure_cases.rs"])
    assert native["native"]["assembly"]["tree"] == native["subject"]["tree"]
    assert native["native"]["reference"]["tree"] == "fd73148b2a5c28d9fdb1cd9a63ce5f61ec35d3ae"
    assert files["native/assembly.jsonl"] == files["native/reference.jsonl"]
    for name in ("reference", "assembly"):
        execution = native["native"][name]["run"]
        assert execution["exit"] == 0 and execution["log"] == binding(files[f"native/{name}.jsonl"])
        package = map_order["builds"][name]
        assert package["tree"] == native["native"][name]["tree"]
        assert sorted(package["features"]) == ["default", "std"] and package["manifest"].endswith("#serde_json@1.0.151")
    assert map_order["builds"]["reference"]["map_source"] == map_order["builds"]["assembly"]["map_source"]
    rows = [json.loads(line) for line in files["native/assembly.jsonl"].splitlines()]
    assert len(rows) == len({(row["version"], row["position"], row["case"]) for row in rows}) == 180
    for row in rows:
        key = min(row["input_key_order"], key=lambda text: text.encode())
        assert row["message"] == f"unknown key `{key}`"
        assert row["path"] == ("$" if row["position"] == "root" else "$.enums[0].loc")
        assert not row["report"]["ok"] and row["report"]["errors"] == [
            {"code": "DECODE_ERROR", "message": f"at {row['path']}: {row['message']}"},
        ]


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
