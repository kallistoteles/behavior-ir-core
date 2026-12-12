"""Verify the streaming SHA-256 boundary and its lifecycle composition."""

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
    assert index["format"] == "core038.lifecycle-digest414.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage414.tar.xz.part{number:02}"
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
               "tree": "f10484ad107898a3bbf440d50a6019003875afd2"}
    composition = read("rust/composition.json")
    assert (composition["base"], composition["tree"]) == (subject["parent_commit"], subject["tree"])
    assert composition["parent_tree"] == "6380aa7156439f62404ac45faeab2ddeb52e4929"
    assert composition["paths"] == ["crates/behavior-core/src/admit/hash.rs"]
    output = read("rust/result.json")
    run = read("rust/LifecycleEncoding409-receipt.json")
    acquisition = read("rust/whole-acquisition-receipt.json")
    assert output["exit"] == run["exit"] == acquisition["exit"] == 0
    assert output["source"] == read("rust/scope.json")["source"] == subject
    assert read("rust/source-after.json") == {**subject, "unchanged": True}
    assert output["input"] == binding(files["rust/LifecycleEncoding409.llbc"]) == acquisition["intermediate"]
    assert "-strict-joins" in run["argv"] and "-warnings-as-errors" in run["argv"]
    for stream in ("stdout", "stderr"):
        assert run[stream] == binding(files[f"rust/LifecycleEncoding409.{stream}"])
    ir = read("rust/LifecycleEncoding409.llbc")
    assert ir["has_errors"] is False
    options = ir["translated"]["options"]
    assert options["start_from"] == ["crate::admit::hash::create", "crate::admit::hash::remove"]
    assert options["opaque"] == ["crate::admit::hash::sha256_chunks"] and options["include"] == options["exclude"] == []
    assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for leaf, expected in (("sha256_chunks", "Opaque"), ("finish", "Transparent")):
        [row] = [row for row in ir["translated"]["fun_decls"] if row and
                 [part["Ident"][0] for part in row["item_meta"]["name"] if "Ident" in part] ==
                 ["behavior_core", "admit", "hash", leaf]]
        assert row["item_meta"]["opacity"] == expected
        if expected == "Opaque":
            assert row["body"] == "Opaque"
            assert read("rust/digest-boundary.json") == {
                "declaration": row["item_meta"]["name"], "opacity": "Opaque", "body": "Opaque"}
        else:
            assert "Structured" in row["body"]
    for name, pin in output["products"].items():
        assert pin == binding(files[f"rust/generated/{name}"])
    identical = read("lean/same-encoder-declarations.json")
    assert set(identical) == {"create", "create_loop", "create_loop.body", "remove", "Enc.str", "Enc.href", "Enc.u32",
                             "Enc.Insts.CoreDefaultDefault.default", "TAG_EFFECT_CREATE", "TAG_EFFECT_REMOVE"}
    for name, sha in identical.items():
        target = re.compile(rb"^def admit\.hash\." + re.escape(name.encode()) +
                            rb"(?=[\s:])[^\n]*\n.*?(?=^/--|^end behavior_core|\Z)", re.M | re.S)
        [declaration] = target.findall(files["rust/generated/Funs.lean"])
        assert binding(declaration)["sha256"] == sha
    for name in ("Types", "Funs", "FunsExternal"):
        template = "FunsExternal_Template" if name == "FunsExternal" else name
        assert files[f"lean/project/LifecycleEncoding409/{name}.lean"] == files[f"rust/generated/{template}.lean"]
    modules = [("LifecycleEncoding409-" + n, "LifecycleEncoding409/" + n, 0) for n in ("Types", "FunsExternal", "Funs")]
    modules += [(n, n, 0) for n in ("EncodingPrimitives", "LifecycleIdentityEncoding", "LifecycleDigestComposition",
                                     "LifecycleDigestAxioms")]
    modules.append(("WrongSeparator", "WrongSeparator", 1))
    for label, module, code in modules:
        receipt = read(f"lean/logs/{label}.json")
        assert receipt["source"] == binding(files[f"lean/project/{module}.lean"])
        assert receipt["log"] == binding(files[f"lean/logs/{label}.log"]) and receipt["exit"] == code
    for label, code, marker in (
        ("digest-fresh-kernel", 0, b"Fresh default kernel accepted 3 roots"),
        ("digest-substituted-proof", 1, b"(kernel) declaration type mismatch"),
    ):
        receipt = read(f"lean/logs/{label}.json")
        log = files[f"lean/logs/{label}.log"]
        assert receipt["log"] == binding(log) and receipt["exit"] == code and marker in log and b"sorryAx" not in log
    assert b"Selected closure contained 4861 declarations" in files["lean/logs/digest-fresh-kernel.log"]
    separator = files["lean/logs/WrongSeparator.log"]
    assert b"Type mismatch" in separator and b"0#u8 ::" in separator and b"1#u8 ::" in separator

    native = read("native/result.json")
    reference = read("native/release-result.json")
    assert native["tree"] == subject["tree"] and native["release_tree"] == reference["release_tree"] == composition["parent_tree"]
    gold, actual = [files[f"native/{name}.jsonl"] for name in ("release", "candidate-identity")]
    assert gold == actual and len(actual.splitlines()) == 184
    assert native["run"]["exit"] == 0 and native["run"]["log"] == binding(actual)
    assert reference["observations"]["release"]["run"]["log"] == binding(gold)
    assert native["link"]["log"] == binding(files["native/candidate-lifecycle_identity_observations-compile.log"])
    assert native["summary"] == reference["summary"] and native["summary"]["creation_hashes"] == 39
    body = files["native/native-build.log"]
    assert native["build"]["exit"] == 0 and native["build"]["log"] == binding(body)
    events = [json.loads(row) for row in body.splitlines() if row.startswith(b"{")]
    [core] = [event for event in events if event.get("reason") == "compiler-artifact" and event["target"]["name"] == "behavior_core"
              and any(value.endswith(".rlib") for value in event["filenames"])]
    assert core["fresh"] is False
    quality = files["native/core-tests.log"]
    assert native["quality"]["exit"] == 0 and native["quality"]["log"] == binding(quality)
    assert native["jsonschema"] == "4.26.0"
    counts = re.findall(rb"^test result: ok\. (\d+) passed; 0 failed; (\d+) ignored", quality, re.M)
    assert (len(counts), sum(int(passed) for passed, _ in counts), sum(int(ignored) for _, ignored in counts)) == (81, 568, 2)
    frames = read("native/expected.json")
    assert len(frames) == 43
    for frame in frames:
        domain = f"behavior.effect.{frame['kind']}.v1".encode("ascii")
        payload = bytes.fromhex(frame["preimage"])
        assert sha256(domain + b"\0" + payload).hexdigest() == frame["digest"]
        assert sha256(domain + b"\1" + payload).hexdigest() != frame["digest"]
    return {"staged_source": subject["tree"], "native_modules": 184, "independent_separator_controls": 43,
            "existing_core_tests_pass": 568, "fresh_roots": 3, "closure_declarations": 4861}


if __name__ == "__main__":
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent))
