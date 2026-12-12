"""Verify the exact integrated lifecycle identity encoders and formal controls."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile


def binding(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def unpack(root):
    index = json.loads((root / "archive-index.json").read_bytes())
    assert index["format"] == "core038.lifecycle-encoding406.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage406.tar.xz.part{number:02}"
        part = (root / item["name"]).read_bytes()
        assert 0 < len(part) <= 45_000 and binding(part) == item["binding"]
        payload.extend(part)
    assert binding(payload) == index["archive"] and len(payload) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=BytesIO(payload), mode="r:xz") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            assert member.isfile() and member.size <= 32 * 1024**2
            assert not path.is_absolute() and ".." not in path.parts
            assert member.name not in files and member.name in index["files"]
            files[member.name] = archive.extractfile(member).read()
            assert binding(files[member.name]) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files


def verify(root):
    files = unpack(root)

    def read(name):
        return json.loads(files[name])

    subject = {"parent_commit": "ae316a7ae4d1e1a6d19cdbce369498aabdff9095",
               "tree": "6380aa7156439f62404ac45faeab2ddeb52e4929"}
    fence_pattern = {
        "400": "crate::admit::hash::{crate::admit::hash::Enc}::finish",
        "403": "crate::admit::hash::_::finish",
    }
    for stage in ("400", "403"):
        path = f"stage{stage}/"
        label = f"LifecycleEncoding{stage}"
        acquisition = read(path + "whole-acquisition-receipt.json")
        translation = read(path + label + "-receipt.json")
        result = read(path + "result.json")
        assert result["source"] == read(path + "scope.json")["source"] == subject
        assert read(path + "source-after.json") == {**subject, "unchanged": True}
        assert result["exit"] == translation["exit"] == acquisition["exit"] == 0
        assert result["input"] == acquisition["intermediate"] == binding(files[path + label + ".llbc"])
        assert "-strict-joins" in translation["argv"] and "-warnings-as-errors" in translation["argv"]
        for stream in ("stdout", "stderr"):
            assert translation[stream] == binding(files[path + label + "." + stream])
        ir = read(path + label + ".llbc")
        assert ir["has_errors"] is False
        options = ir["translated"]["options"]
        assert options["start_from"] == ["crate::admit::hash::create", "crate::admit::hash::remove"]
        assert options["opaque"] == [fence_pattern[stage]] and options["include"] == options["exclude"] == []
        assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
        [digest] = [row for row in ir["translated"]["fun_decls"] if row and
                    [part["Ident"][0] for part in row["item_meta"]["name"] if "Ident" in part] ==
                    ["behavior_core", "admit", "hash", "finish"]]
        if stage == "403":
            assert digest["body"] == digest["item_meta"]["opacity"] == "Opaque"
            assert read(path + "digest-boundary.json") == {
                "declaration": digest["item_meta"]["name"], "opacity": "Opaque", "body": "Opaque"}
        else:
            assert digest["item_meta"]["opacity"] == "Transparent" and "Structured" in digest["body"]
        assert len(result["products"]) == (6 if stage == "400" else 5)
        for name, pin in result["products"].items():
            assert pin == binding(files[path + "generated/" + name])

    for name in ("create", "create_loop", "create_loop.body", "remove", "Enc.str", "Enc.href", "Enc.u32",
                 "Enc.Insts.CoreDefaultDefault.default", "TAG_EFFECT_CREATE", "TAG_EFFECT_REMOVE"):
        target = re.compile(rb"^def admit\.hash\." + re.escape(name.encode()) +
                            rb"(?=[\s:])[^\n]*\n.*?(?=^/--|^end behavior_core|\Z)", re.M | re.S)
        left, right = [target.findall(files[f"stage{stage}/generated/Funs.lean"]) for stage in ("400", "403")]
        assert len(left) == len(right) == 1 and left == right, name

    for name in ("Types", "Funs", "FunsExternal"):
        template = "FunsExternal_Template" if name == "FunsExternal" else name
        assert files[f"lean/project/LifecycleEncoding403/{name}.lean"] == files[f"stage403/generated/{template}.lean"]
    modules = [("LifecycleEncoding403-" + name, "LifecycleEncoding403/" + name, 0)
               for name in ("Types", "FunsExternal", "Funs")]
    modules += [(name, name, 0) for name in ("EncodingPrimitives", "LifecycleIdentityEncoding", "LifecycleEncodingAxioms")]
    modules += [(name, name, 1) for name in ("WrongCreationOrder", "WrongRemovalTag")]
    for label, module, code in modules:
        receipt = read(f"lean/logs/{label}.json")
        assert receipt["source"] == binding(files[f"lean/project/{module}.lean"])
        assert receipt["log"] == binding(files[f"lean/logs/{label}.log"]) and receipt["exit"] == code
    for label, code, marker in (
        ("lifecycle-fresh-kernel", 0, b"Fresh default kernel accepted 3 roots"),
        ("lifecycle-substituted-proof", 1, b"(kernel) declaration type mismatch"),
    ):
        receipt = read(f"lean/logs/{label}.json")
        log = files[f"lean/logs/{label}.log"]
        assert receipt["log"] == binding(log) and receipt["exit"] == code and marker in log and b"sorryAx" not in log
    assert b"Selected closure contained 4838 declarations" in files["lean/logs/lifecycle-fresh-kernel.log"]
    good = files["lean/project/LifecycleIdentityEncoding.lean"]
    for module, initial, changed in (
        ("WrongRemovalTag", b'(toStr "behavior.effect.remove.v1")', b'(toStr "behavior.effect.create.v1")'),
        ("WrongCreationOrder", b"                                  createFrame entity identity fields) "
         + "⦄ := by".encode(),
         b"                                  (textFrame (strBytes entity).val ++ identity.val ++ countFrame fields.val.length ++\n"
         + b"                                     fields.val.reverse.flatMap fieldFrame)) " + "⦄ := by".encode()),
    ):
        actual = files[f"lean/project/{module}.lean"]
        assert good.count(initial) == 1
        assert good.replace(initial, changed).replace(b"namespace LifecycleIdentityEncoding", ("namespace " + module).encode()).replace(
            b"end LifecycleIdentityEncoding", ("end " + module).encode()) == actual
        assert b"Type mismatch" in files[f"lean/logs/{module}.log"]
    return {"release_tree": subject["tree"], "rigid_opaque_digest": True, "matching_generated_definitions": 10,
            "fresh_lean_roots": 3, "closure_declarations": 4838, "negative_controls": 3}


if __name__ == "__main__":
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent))
