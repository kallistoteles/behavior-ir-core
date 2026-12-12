"""Verify the archived type-checking evidence using only the published files."""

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
    assert index["format"] == "core038.ordered-typecheck311.v1"
    archive = bytearray()
    for number, item in enumerate(index["parts"], 1):
        name = f"stage311.tar.xz.part{number:02}"
        assert item["name"] == name and binding((part := (root / name).read_bytes())) == item["binding"]
        assert 0 < len(part) <= 45_000
        archive.extend(part)
    assert binding(archive) == index["archive"] and len(archive) <= 5 * 1024**2
    files = {}
    with tarfile.open(fileobj=BytesIO(archive), mode="r:xz") as tar:
        for entry in tar:
            path = PurePosixPath(entry.name)
            assert entry.isfile() and entry.size <= 20 * 1024**2
            assert not path.is_absolute() and ".." not in path.parts
            assert entry.name not in files and entry.name in index["files"]
            data = tar.extractfile(entry).read()
            assert binding(data) == index["files"][entry.name]
            files[entry.name] = data
    assert files.keys() == index["files"].keys()
    return files


def verify(root):
    files = unpack(root)
    def read(name):
        return json.loads(files[name])

    scoped = read("scoped/result.json")
    whole = read("whole/result.json")
    whole_before = read("whole/comparison.json")
    assert read("scoped/composition.json")["tree"] == scoped["source"]["tree"]
    assert scoped["source"] == whole["source"] == whole_before["result"]["source"]
    assert scoped["exit"] == 0 and whole["exit"] == 2 and whole["products"] == {}
    assert len(whole_before["remaining"]["primary_diagnostics"]) == whole_before["count"] == 29
    assert whole_before["previous_count"] == 35
    assert sum(whole_before["remaining"]["owner_families"].values()) == 29
    assert binding(files["scoped/typecheck310.llbc"]) == scoped["input"]
    assert binding(files["source.patch"]) == binding((root / "source.patch").read_bytes())
    for name in ("Funs.lean", "Types.lean"):
        assert binding(files[f"scoped/project/Typecheck310/{name}"]) == scoped["products"][name]
    for label, status in (("TypecheckContract", 0), ("typecheck-fresh-kernel", 0),
                          ("typecheck-invalid-proof", 1), ("TypecheckWrongLookup", 1)):
        result = read(f"scoped/logs/{label}.json")
        assert result["exit"] == status
        assert result["log"] == binding(files[f"scoped/logs/{label}.log"])
    assert b"6 roots" in files["scoped/logs/typecheck-fresh-kernel.log"]
    assert b"3966 declarations" in files["scoped/logs/typecheck-fresh-kernel.log"]
    assert b"parameterStopsAtMatch" in files["scoped/logs/typecheck-invalid-proof.log"]
    assert b"unsolved goals" in files["scoped/logs/TypecheckWrongLookup.log"]
    exact = files["scoped/project/Typecheck310/Funs.lean"]
    match_arm = b"    if b\n    then ok (done index)\n    else let index1"
    assert exact.count(match_arm) == 1
    assert files["scoped/project/Typecheck310/FunsWrongLookup.lean"] == exact.replace(match_arm, match_arm.replace(b"done index", b"cont index"))
    native = read("native/enum-native.json")
    assert native["composition"]["tree"] == scoped["source"]["tree"]
    for entries, label, count in ((native, "enum-observations", 1036),
                                  (native["bindings"], "candidate-observations", 46)):
        previous, candidate = entries["baseline"], entries["variant"]
        assert previous["executable"] != candidate["executable"]
        assert previous["cases"] == candidate["cases"] == count
        data = files[f"native/variant-{label}.log"]
        assert candidate["run"]["log"] == previous["run"]["log"] == binding(data)
        assert len(data.splitlines()) == count
    assert native["variant"]["outcomes"] == {"admitted":78, "INVALID_LITERAL":928,
            "UNMAPPED_ENUM_VALUE":30, "transformed":192, "transform_refused":42}
    old, new = (native["frozen_admission"][role] for role in ("baseline", "variant"))
    assert old["executable"] != new["executable"]
    for label, size in (("admission202", 202), ("graphs512", 512)):
        data = files[f"native/variant-{label}.log"]
        assert old["matrices"][label]["run"]["log"] == new["matrices"][label]["run"]["log"] == binding(data)
        assert len(data.splitlines()) == size
    totals = read("native/full-native-test.json")
    log = files["native/full-native-test.log"]
    suites = re.findall(rb"^test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored;", log, re.M)
    assert totals["tree"] == scoped["source"]["tree"] and totals["run"]["exit"] == 0
    assert totals["run"]["log"] == binding(log) and totals["suites"] == len(suites)
    assert totals["totals"] == dict(zip(("passed", "failed", "ignored"), map(sum, zip(*(map(int, s) for s in suites), strict=True)), strict=True))
    return totals["totals"]


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent
    print(verify(folder))
