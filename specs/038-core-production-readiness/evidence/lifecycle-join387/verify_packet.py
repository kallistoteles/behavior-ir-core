"""Verify exact lifecycle diagnostics and their native comparison."""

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
    assert index["format"] == "core038.lifecycle-join387.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage387.tar.xz.part{number:02}"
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

    reports = (
        ("382", b"InterpAbs.ml, line 940", b"lines 2205:30-2214:22", "925ad00126dbf0e7f2f653e1edbe109253aa8e46"),
        ("383", b"InterpJoin.ml, line 1571", b"lines 2113:16-2140:17", "cf3a1bcaf0fc07e7e867a4fb8c4e96f720587a77"),
    )
    for stage, cause, span, tree in reports:
        prefix = f"stage{stage}/"
        result = read(prefix + "result.json")
        acquire = read(prefix + "whole-acquisition-receipt.json")
        scope = read(prefix + "scope.json")
        label = f"lifecycle{stage}"
        translate = read(prefix + label + "-receipt.json")
        assert result["source"]["tree"] == acquire["input_tree"] == scope["source"]["tree"] == tree
        assert read(prefix + "source-after.json") == {**result["source"], "unchanged": True}
        assert acquire["exit"] == 0 and acquire["stop"] is None
        assert result["input"] == acquire["intermediate"] == binding(files[prefix + label + ".llbc"])
        assert translate["exit"] == result["exit"] == 2 and not result["products"]
        for stream in ("stdout", "stderr"):
            assert translate[stream] == binding(files[prefix + label + "." + stream])
        report = files[prefix + label + ".stdout"]
        assert cause in report and span in report
        ir = read(prefix + label + ".llbc")
        assert ir["has_errors"] is False
        options = ir["translated"]["options"]
        assert options["opaque"] == scope["explicit_opaque_items"] == [
            "crate::admit::typecheck::_::expr", "crate::pretty::text"]
        assert options["start_from"] == ["crate::admit::typecheck::lifecycle"]
        assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))

    native = read("native/lifecycle-native.json")
    assert native["composition"]["tree"] == reports[1][-1]
    assert native["composition"]["parent_tree"] == reports[0][-1]
    prefix = "native/"
    assert native["corpus"] == binding(files[prefix + "lifecycle-corpus.json"])
    assert native["build"]["log"] == binding(files[prefix + "native-build.log"])
    build = [json.loads(line) for line in files[prefix + "native-build.log"].splitlines() if line.startswith(b"{")]
    [core] = [row for row in build if row.get("reason") == "compiler-artifact" and
              row["target"]["name"] == "behavior_core" and any(name.endswith(".rlib") for name in row["filenames"])]
    assert core["fresh"] is False and native["build"]["exit"] == 0
    original, candidate = [native["observations"][arm] for arm in ("parent", "candidate")]
    before, after = [files[prefix + arm + "-lifecycle-admission.log"] for arm in ("parent", "candidate")]
    assert before == after and len(after.splitlines()) == original["cases"] == candidate["cases"] == 150
    assert binding(before) == original["run"]["log"] == candidate["run"]["log"]
    assert original["binary"] != candidate["binary"] and original["run"]["exit"] == candidate["run"]["exit"] == 0
    before, after = [files[prefix + arm + "-removal.log"] for arm in ("reference", "candidate")]
    assert before == after and len(after.splitlines()) == 6
    assert native["removed_branch_observations"]["log"] == binding(after)
    assert native["removed_branch_observations"]["exit"] == 0
    observed = {}
    for item in map(json.loads, after.splitlines()):
        diagnostics = json.loads(item["text_admission"]["report"]).get("errors", [])
        observed[item["path"]] = [[row["code"], row["message"]] for row in diagnostics]
    expected = read(prefix + "removal-expected.json")
    assert observed == expected and [row[0] for row in observed["read-only-then-scalar"]] == [
        "EFFECT_ON_READONLY", "TYPE_MISMATCH"]
    before, after = [files[prefix + arm + "-identity-boundary.jsonl"] for arm in ("parent", "candidate")]
    assert before == after and len(after.splitlines()) == 10
    identity = read(prefix + "identity-boundary-result.json")
    assert len(identity) == 10 and [key for key, values in identity.items() if "RESERVED_NAME" in values] == ["id"]
    for codes, item in zip(identity.values(), map(json.loads, after.splitlines()), strict=True):
        assert codes == [row["code"] for row in json.loads(item["text_admission"]["report"])["errors"]]
    existing = files[prefix + "existing-tests.log"]
    assert native["existing_tests"]["exit"] == 0 and native["existing_tests"]["log"] == binding(existing)
    assert re.findall(rb"^test result: ok\. (\d+) passed; 0 failed; 0 ignored", existing, re.M) == [b"5", b"3", b"3"]
    return {"exact_native_observations": 166, "native_existing_tests": 11,
            "lifecycle_translation_failures": 2, "generated_lean_products": 0}


if __name__ == "__main__":
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent))
