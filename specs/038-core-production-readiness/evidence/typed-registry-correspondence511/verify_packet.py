"""Verify the independently published source, proof receipts and comparisons."""

from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.typed-registry-correspondence511.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage511.tar.xz.part{slot:02d}"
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
    raw = files["source/Funs.lean"]
    assert binding(raw) == source["products"]["Funs.lean"]
    assert binding(files["source/typecheck.rs"]) == json_file("source/source-before.json")["files"]["crates/behavior-core/src/admit/typecheck.rs"]
    start = b"def admit.typecheck.derived_item\n"
    end = b"/-- [behavior_core::admit::typecheck::ordered_derived_items]: loop body 0:"
    assert raw.count(start) == raw.count(end) == 1
    original = raw[raw.index(start):].split(end)[0].rstrip() + b"\n\n"
    controls = json_file("lean/control-binding.json")
    assert binding(original) == controls["emitted"]
    rebound = original.replace(start, b"noncomputable def emittedDerivedItemControl\n")
    old_code = b'(toStr\n                    "DECLARED_TYPE_MISMATCH")'
    old_report = b"""          ok (none,
            (expr_back
              { ctx with errs := (require_boolean_back ctx1).errs }).errs)"""
    assert rebound.count(old_code) == rebound.count(old_report) == 1
    expected = {
        "ReboundOriginalDerivedItem": (rebound, 0, None),
        "ReboundWrongDeclaredCode": (rebound.replace(old_code, old_code.replace(
            b"DECLARED_TYPE_MISMATCH", b"WRONG_DECLARED_CODE"), 1), 1, b"WRONG_DECLARED_CODE"),
        "ReboundDroppedRuleReport": (rebound.replace(old_report, b"          ok (none, errs)", 1), 1, b"exactErrors"),
    }
    theorem = files["lean/project/NativeDerivedItem.lean"]
    assert theorem.count(b"admit.typecheck.derived_item") == 2
    before, after = theorem.replace(b"admit.typecheck.derived_item", b"emittedDerivedItemControl").split(b"namespace NativeDerivedItem\n", 1)
    for name, (body, code, error) in expected.items():
        compiled = files[f"lean/project/{name}.lean"]
        wanted = before + body + b"namespace NativeDerivedItem\n" + after
        assert compiled == wanted
        assert controls["variants"][name] == {"function": binding(body), "module": binding(compiled), "expect": code}
        receipt = json_file(f"lean/logs/{name}.json")
        log = files[f"lean/logs/{name}.log"]
        assert receipt["exit"] == code and receipt["source"] == binding(compiled) and receipt["log"] == binding(log)
        if error is not None:
            assert error in log

    modules = json_file("lean/module-receipts.json")
    for name, label in modules.items():
        receipt = json_file(f"lean/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"lean/project/{name}.lean"])
    for suffix, code in (("fresh-kernel", 0), ("substituted-proof", 1)):
        label = f"lean/logs/derived-item-{suffix}"
        receipt = json_file(label + ".json")
        log = files[label + ".log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log)
        if code:
            assert b"declaration type mismatch, 'NativeTypedRegistry.exactTypedRegistry'" in log
        else:
            assert b"Fresh default kernel accepted 7 roots" in log
    result = json_file("native/compared.json")
    assert result["trial_tree"] == source["source"]["tree"]
    assert result["trial_binary"] != result["release_binary"]
    records = files["native/release.jsonl"]
    assert binding(records) == result["outcomes"]
    expected = json_file("native/expected.json")
    counts = Counter()
    seen = set()
    for data in records.splitlines():
        case = json.loads(data)
        path = case["path"]
        assert path not in seen
        seen.add(path)
        errors = expected[path]
        for form in ("text_admission", "wire_admission"):
            observation = case[form]
            report = json.loads(observation["report"])
            assert report["errors"] == errors
            assert report["ok"] == (observation["module_debug"] is not None) == (not errors)
        counts[errors[0]["code"] if errors else "accepted"] += 1
    assert seen == expected.keys() and len(seen) == result["cases"] == 28
    assert counts == result["counts"]
    return len(files)


if __name__ == "__main__":
    print(f"Verified {verify(Path(__file__).absolute().parent)} archive entries, seven proof roots, three controls and 28 public results.")
