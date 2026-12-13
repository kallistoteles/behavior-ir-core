"""Verify the independently published source, proof receipts and comparisons."""

from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.ordered-parameter-correspondence512.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage512.tar.xz.part{slot:02d}"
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

    source = json_file("source/result.json")
    assert source["exit"] == 0
    assert source["source"]["tree"] == "379c7c17f4717aaebc9ab4fd08aa26e26bb74b3a"
    before = json_file("source/source-before.json")
    for path in ("admit/resolve.rs", "admit/mod.rs", "admit/typecheck.rs"):
        assert binding(files[f"source/{path}"]) == before["files"][f"crates/behavior-core/src/{path}"]
    raw = files["source/Funs.lean"]
    assert binding(raw) == source["products"]["Funs.lean"]
    start = b"def admit.resolve.params_loop.body\n"
    end = b"/-- [behavior_core::admit::resolve::params]: loop 0:"
    assert raw.count(start) == raw.count(end) == 1
    original = raw[raw.index(start):].split(end)[0].rstrip() + b"\n\n"
    controls = json_file("lean/control-binding.json")
    assert binding(original) == controls["emitted"]
    rebound = original.replace(start, b"noncomputable def emittedParameterControl\n")
    old_code = b'toStr "DUPLICATE_NAME"'
    new_code = b'toStr "WRONG_PARAMETER_DUPLICATE"'
    assert rebound.count(old_code) == 1
    variants = {"ReboundOriginalParameterStep": (rebound, 0),
                "ReboundAlteredParameterStep": (rebound.replace(old_code, new_code, 1), 1)}
    theorem = files["lean/project/NativeParameterPrefixStep.lean"]
    assert theorem.count(b"admit.resolve.params_loop.body") == 2
    before, after = theorem.replace(b"admit.resolve.params_loop.body", b"emittedParameterControl").split(b"namespace NativeParameterPrefixStep\n", 1)
    for name, (body, code) in variants.items():
        compiled = files[f"lean/project/{name}.lean"]
        wanted = before + b"open ControlFlow\n\n" + body + b"namespace NativeParameterPrefixStep\n" + after
        assert compiled == wanted
        assert controls["variants"][name] == {"function": binding(body), "module": binding(compiled), "expect": code}
        receipt = json_file(f"lean/logs/{name}.json")
        log = files[f"lean/logs/{name}.log"]
        assert receipt["exit"] == code and receipt["source"] == binding(compiled) and receipt["log"] == binding(log)
        if code:
            assert b"WRONG_PARAMETER_DUPLICATE" in log
    parent_theorem = files["source/NativeDerivedItem.lean"]
    parent_receipt = json_file("source/derived-item-closed-all-cases.json")
    assert parent_receipt["exit"] == 0 and parent_receipt["source"] == binding(parent_theorem)
    modules = json_file("lean/module-receipts.json")
    for name, label in modules.items():
        receipt = json_file(f"lean/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"lean/project/{name}.lean"])
    for suffix, code in (("fresh-kernel", 0), ("substituted-proof", 1)):
        label = f"lean/logs/parameter-prefix-{suffix}"
        receipt = json_file(label + ".json")
        log = files[label + ".log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log)
        if code:
            assert b"declaration type mismatch, 'NativeDerivedItemWithParameters.exactAfterParameters'" in log
        else:
            assert b"Fresh default kernel accepted 10 roots" in log

    comparison = json_file("native/comparison.json")
    assert comparison["trial_tree"] == source["source"]["tree"]
    assert comparison["trial_binary"] != comparison["release_binary"]
    records = files["native/release.jsonl"]
    assert binding(records) == comparison["outcomes"]
    expected = json_file("native/expected.json")
    accumulated = json_file("native/expected-accumulation.json")
    assert expected == {key: sorted(diagnostics, key=lambda row: (row["loc"]["file"], row["loc"]["line"], row["code"]))
                        for key, diagnostics in accumulated.items()}
    totals = Counter()
    seen = set()
    for data in records.splitlines():
        case = json.loads(data)
        key = case["path"]
        assert key not in seen
        seen.add(key)
        errors = expected[key]
        for form in ("text_admission", "wire_admission"):
            observation = case[form]
            report = json.loads(observation["report"])
            assert report["errors"] == errors
            assert report["ok"] == (observation["module_debug"] is not None) == (not errors)
        totals["denied" if errors else "accepted"] += 1
        totals["diagnostics"] += len(errors)
    assert seen == expected.keys() and len(seen) == comparison["cases"] == 40
    assert dict(totals) == {"accepted": 4, "denied": 36, "diagnostics": 52}
    assert all(comparison[key] == count for key, count in totals.items())
    return len(files)


if __name__ == "__main__":
    print(f"Verified {verify(Path(__file__).absolute().parent)} archive entries, ten proof roots and 40 public results.")
