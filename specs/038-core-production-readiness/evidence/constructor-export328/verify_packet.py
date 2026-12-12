"""Verify the frozen Rust inputs, native comparisons, translator trials and Lean diagnostics."""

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
    assert index["format"] == "core038.constructor-export328.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage328.tar.xz.part{number:02}"
        part = (root / item["name"]).read_bytes()
        assert 0 < len(part) <= 45_000 and binding(part) == item["binding"]
        payload.extend(part)
    assert binding(payload) == index["archive"] and len(payload) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=BytesIO(payload), mode="r:xz") as archive:
        for member in archive:
            path = PurePosixPath(member.name)
            assert member.isfile() and member.size <= 16 * 1024**2
            assert not path.is_absolute() and ".." not in path.parts
            assert member.name not in files and member.name in index["files"]
            files[member.name] = archive.extractfile(member).read()
            assert binding(files[member.name]) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files


def clean(raw):
    return re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", raw.decode())


def violations(log):
    return [int(line) for line in re.findall(r"Funs\.lean:(\d+):\d+: error: Application type mismatch", log)]


def verify(root):
    files = unpack(root)

    def read(name):
        return json.loads(files[name])

    original = read("whole323/stock-result.json")
    guarded = read("whole323/whole317-result.json")
    assert original == guarded and guarded["exit"] == 2 and not guarded["products"]
    comparison = read("whole323/diagnostic-comparison.json")
    assert comparison["previous_count"] == comparison["count"] == 22
    assert not comparison["removed"] and not comparison["added"]
    assert clean(files["whole323/whole317.stdout"]).count("InterpExpansion.ml, line 451") >= 1

    export = read("stage324/result.json")
    assert export["exit"] == 0 and len(export["products"]) == 6
    for name, value in export["products"].items():
        assert value == binding(files[f"stage324/generated/{name}"])
    native = read("stage324/native-observations.json")
    tests = read("stage324/full-native-test.json")
    assert native["composition"]["tree"] == tests["tree"] == export["source"]["tree"]
    assert (native["cases"], native["accepted"]) == (52, 16)
    assert native["baseline"]["log"] == binding(files["stage324/baseline.log"])
    assert native["variant"]["log"] == binding(files["stage324/variant.log"])
    assert files["stage324/baseline.log"] == files["stage324/variant.log"]
    assert tests["run"]["exit"] == 0 and tests["totals"] == {"passed": 568, "failed": 0, "ignored": 2}
    assert tests["run"]["log"] == binding(files["stage324/full-native-test.log"])
    for name in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        run = read(f"stage324/logs/Constructor324-{name}.json")
        assert run["exit"] == (1 if name == "Funs" else 0)
        assert run["log"] == binding(files[f"stage324/logs/Constructor324-{name}.log"])
        assert run["source"] == binding(files[f"stage324/project/Constructor324/{name}.lean"])

    exact_scope = read("stage325/result.json")
    control = {}
    for arm in ("shared-diagnostic", "shared-guarded"):
        result = read(f"stage326/{arm}/result.json")
        compiler = read(f"stage326/{arm}-compiler.json")
        assert result["compiler"] == compiler["compiler"] and compiler["build"]["exit"] == 0
        assert compiler["source"] == binding(files[f"stage326/{arm}.ml"])
        for label in ("field318", "operand319"):
            check = result["checks"][label]
            assert check == read(f"stage326/{label}-original.json") and check["exit"] == 0
        attempt = result["checks"]["constructor325"]
        assert attempt == exact_scope and attempt["exit"] == 2 and not attempt["products"]
        receipt = read(f"stage326/{arm}/constructor325-receipt.json")
        assert receipt["exit"] == 2 and receipt["stop"] is None
        stdout = files[f"stage326/{arm}/constructor325.stdout"]
        assert receipt["stdout"] == binding(stdout)
        control[arm] = clean(stdout)
    assert "InterpExpansion.ml, line 451" in clean(files["stage325/constructor325.stdout"])
    assert "Unrelated shared borrow projection has retained loans" in control["shared-diagnostic"]
    assert "InterpMatchCtxs.ml, line 240" in control["shared-guarded"]
    assert "Unrelated shared borrow projection has retained loans" not in control["shared-guarded"]

    continued = read("stage327/iteration-native.json")
    baseline, candidate = [continued["results"][arm] for arm in ("baseline", "variant")]
    assert continued["count"] == 760 and continued["build"]["exit"] == 0
    assert continued["composition"]["parent_tree"] == export["source"]["tree"]
    assert continued["baseline_library"] == native["library"] and continued["library"] != native["library"]
    assert baseline["candidate_arguments"]["cases"] == candidate["candidate_arguments"]["cases"] == 46
    assert baseline["candidate_arguments"]["run"]["log"] == candidate["candidate_arguments"]["run"]["log"]
    assert baseline["candidate_arguments"]["executable"] != candidate["candidate_arguments"]["executable"]
    for case, count in (("admission202", 202), ("graphs512", 512)):
        old = baseline["admissions"]["matrices"][case]
        new = candidate["admissions"]["matrices"][case]
        output = files[f"stage327/baseline-{case}.log"]
        assert old["cases"] == new["cases"] == count == len(output.splitlines())
        assert old["run"]["log"] == new["run"]["log"] == binding(output)
    assert baseline["admissions"]["executable"] != candidate["admissions"]["executable"]

    whole = read("stage327/result.json")
    receipt = read("stage327/whole327-receipt.json")
    assert whole["source"]["tree"] == continued["composition"]["tree"]
    assert whole["exit"] == receipt["exit"] == 2 and not whole["products"] and receipt["stop"] is None
    assert receipt["stdout"] == binding(files["stage327/whole327.stdout"])
    diagnosed = read("stage327/diagnostic-comparison.json")
    assert diagnosed["previous_count"] == 22 and diagnosed["count"] == 17
    assert len(diagnosed["removed"]) == 7 and len(diagnosed["added"]) == 2

    tokens = read("stage328/token-changes.json")
    lines = files["stage324/generated/Funs.lean"].decode().splitlines(keepends=True)
    assert tokens["input"] == export["products"]["Funs.lean"]["sha256"]
    assert list(tokens["lines"]) == ["15461", "15473", "15588", "15974"]
    for number, change in tokens["lines"].items():
        index = int(number) - 1
        line = lines[index]
        assert line.rstrip() == change["before"]
        assert change["after"].replace("_root_.", "") == change["before"]
        lines[index] = change["after"] + "\n"
    qualified = "".join(lines).encode()
    assert tokens["output"] == binding(qualified)["sha256"]
    prior = clean(files["stage324/logs/Constructor324-Funs.log"])
    after = clean(files["stage328/qualified-type-tokens.log"])
    assert read("stage328/qualified-type-tokens.json")["source"] == binding(qualified)
    assert read("stage328/qualified-type-tokens.json")["log"] == binding(after.encode())
    assert read("stage328/qualified-type-tokens.json")["exit"] == 1
    assert set(violations(prior)) - set(violations(after)) == {15465, 15473, 15588, 15974}
    assert {672, 678, 16238, 16241, 16249, 16252} <= set(violations(after))
    return {"whole_diagnostics": [22, 17], "export_files": 6, "core_tests": 568,
            "exact_native_rows": [52, 760], "elaboration_primary_errors_removed": 4}


if __name__ == "__main__":
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent))
