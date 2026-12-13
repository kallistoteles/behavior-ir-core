"""Verify the independently published source, proof receipts and comparisons."""

from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.wire-type-correspondence513.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage513.tar.xz.part{slot:02d}"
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
    for path in ("admit/resolve.rs", "semantic/types.rs", "wire.rs"):
        assert binding(files[f"source/{path}"]) == before["files"][f"crates/behavior-core/src/{path}"]
    raw = files["source/Funs.lean"]
    assert binding(raw) == source["products"]["Funs.lean"]
    start = b"def admit.resolve.resolve_type\n"
    assert raw.count(start) == 1
    original = raw[raw.index(start):].split(b"\npartial_fixpoint", 1)[0] + b"\npartial_fixpoint\n\n"
    controls = json_file("lean/control-binding.json")
    assert binding(original) == controls["emitted"]
    rebound = original.replace(b"admit.resolve.resolve_type", b"emittedWireTypeResolver")
    rebound = rebound.replace(b"def emittedWireTypeResolver\n", b"noncomputable def emittedWireTypeResolver\n", 1)
    a, b = rebound.index(b"  | wire.WType.Enum "), rebound.index(b"  | wire.WType.Nominal ")
    enum = rebound[a:b]
    assert enum.count(b'"UNKNOWN_TYPE"') == 1
    wrong_code = rebound[:a] + enum.replace(b'"UNKNOWN_TYPE"', b'"WRONG_ENUM_LOOKUP_CODE"') + rebound[b:]
    a, b = rebound.index(b"  | wire.WType.Ref entity"), rebound.index(b"  | wire.WType.Entity entity")
    reference = rebound[a:b]
    assert reference.count(b"semantic.types.Type.Id s") == 3
    wrong_type = rebound[:a] + reference.replace(b"semantic.types.Type.Id s", b"semantic.types.Type.Entity s") + rebound[b:]
    variants = {"ReboundOriginalWireType": (rebound, 0, ()),
                "ReboundWrongEnumCode": (wrong_code, 1, (b"WRONG_ENUM_LOOKUP_CODE",)),
                "ReboundWrongReferenceType": (wrong_type, 1, (b"case Ref.true", "⊢ False".encode()))}
    theorem = files["lean/project/NativeWireTypeResolution.lean"]
    assert theorem.count(b"admit.resolve.resolve_type") == 2
    before, after = theorem.replace(b"admit.resolve.resolve_type", b"emittedWireTypeResolver").split(b"namespace NativeWireTypeResolution\n", 1)
    for name, (body, code, required) in variants.items():
        compiled = files[f"lean/project/{name}.lean"]
        wanted = before + body + b"namespace NativeWireTypeResolution\n" + after
        assert compiled == wanted
        assert controls["variants"][name] == {"function": binding(body), "module": binding(compiled), "expect": code}
        receipt = json_file(f"lean/logs/{name}.json")
        log = files[f"lean/logs/{name}.log"]
        assert receipt["exit"] == code and receipt["source"] == binding(compiled) and receipt["log"] == binding(log)
        assert all(term in log for term in required)
    revisions = json_file("lean/bounded-parameter-binding.json")
    for original, pin in revisions.items():
        assert pin["input"] == binding(files[f"previous/{original}.lean"])
        assert pin["output"] == binding(files[f"lean/project/{pin['module']}"])
    tail = json_file("lean/bounded-tail-binding.json")
    assert tail["completion"]["previous"] == binding(files["previous/NativeDerivedCompletion.lean"])
    assert tail["declaration"]["previous"] == binding(files["lean/project/NativeDerivedItemWithBoundedParameters.lean"])
    for updated in tail.values():
        assert updated["current"] == binding(files[f"lean/project/{updated['module']}.lean"])
    modules = json_file("lean/module-receipts.json")
    for name, label in modules.items():
        receipt = json_file(f"lean/logs/{label}.json")
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"lean/project/{name}.lean"])
    for suffix, code in (("fresh-kernel", 0), ("substituted-proof", 1)):
        label = f"lean/logs/wire-type-{suffix}"
        receipt = json_file(label + ".json")
        log = files[label + ".log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log)
        if code:
            assert b"declaration type mismatch, 'NativeTypeDeclarationComposition.exactDeclaration'" in log
        else:
            assert b"Fresh default kernel accepted 6 roots" in log and b"closure contained 7998 declarations" in log

    comparison = json_file("native/comparison.json")
    assert comparison["trial_tree"] == source["source"]["tree"]
    assert comparison["trial_binary"] != comparison["release_binary"]
    records = files["native/release.jsonl"]
    assert binding(records) == comparison["outcomes"]
    expected = json_file("native/expected.json")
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
        totals[errors[0]["code"] if errors else "accepted"] += 1
    assert seen == expected.keys() and len(seen) == comparison["cases"] == 68
    assert dict(totals) == comparison["counts"]
    assert totals["accepted"] == 22
    return len(files)


if __name__ == "__main__":
    print(f"Verified {verify(Path(__file__).absolute().parent)} archive entries, six proof roots and 68 public results.")
