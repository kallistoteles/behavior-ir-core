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
    assert index["format"] == "core038.reference-constructor-kernel331.v1"
    payload = bytearray()
    for number, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage331.tar.xz.part{number:02}"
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


def verify(root):
    files = unpack(root)

    def read(name):
        return json.loads(files[name])

    translation = read("stage329/constructor324-qualified-result.json")
    assert translation["exit"] == 0
    assert translation["source"]["tree"] == "3a5713d429de2a52feacbe493f137715fce5d9ae"
    original = files["stage329/constructor324/Funs.lean"]
    assert binding(original) == translation["products"]["Funs.lean"]
    for case in ("Field318", "Operand319"):
        assert read(f"stage329/control-kernel-{case}.json")["exit"] == 0
        assert b"Fresh default kernel accepted 1 roots" in files[f"stage329/control-kernel-{case}.log"]
    assert b"def semantic.types.promote.closure := _root_.Unit" in files["stage329/constructor324/Types.lean"]
    diagnostics = files["stage329/Constructor324-qualified-Funs.log"]
    assert diagnostics.count(b"error: Application type mismatch") == 2 and b"uses `sorry`" not in diagnostics
    assert b"typenum.type_operators.IsLess Clause0_Clause0_Clause0_BlockSize" in diagnostics
    assert read("stage329/Constructor324-qualified-Funs.json")["source"] == binding(original)

    digest = read("stage331/size-diagnostic-inputs.json")
    patched = files["stage331/patched-Funs.lean"]
    assert digest["input"] == binding(original) and digest["output"] == binding(patched)
    assert digest["replacements_in_one_declaration"] == 2
    head = b"def digest.core_api.wrapper.CoreWrapper.Insts.DigestFixedOutput {T : Type _}"
    start = original.index(head)
    stop = original.index(b"\n/-- Trait implementation:", start)
    old_size, new_size = map(str.encode, digest["paired_paths"])
    changed, sites = re.subn(rb"\b" + old_size + rb"\b", new_size,
                            original[start:stop].replace(b"  {"+old_size+b" : Type _}\n", b""))
    assert sites == 2 and patched == original[:start] + changed + original[stop:]
    finish = b"def admit.typecheck.Ctx.finish_operator\n"
    assert original[original.index(finish):] == patched[patched.index(finish):]
    assert read("stage331/associated-size-Funs.json")["exit"] == 0
    assert read("stage331/associated-size-Funs.json")["source"] == binding(patched)
    assert read("stage331/constructor-selection.json")["exit"] == 0
    assert read("stage331/constructor-selection.json")["source"] == binding(files["stage331/ConstructorSelection.lean"])
    axiom_report = files["stage331/constructor-axioms.log"].decode()
    names = [name.strip() for name in axiom_report[axiom_report.index("[")+1:axiom_report.rindex("]")].split(",")]
    assert len(names) == len(set(names)) == 151 and "sorryAx" not in names
    assert all(("`"+name).encode() in files["stage331/ReplayConstructorSelection.lean"] for name in names)
    assert read("stage331/constructor-fresh-kernel.json")["exit"] == 0
    assert b"Selected closure contained 5943 declarations" in files["stage331/constructor-fresh-kernel.log"]
    negative = read("stage331/constructor-substituted-proof.json")
    assert negative["exit"] != 0 and b"type mismatch" in files["stage331/constructor-substituted-proof.log"]
    assert negative["log"] == binding(files["stage331/constructor-substituted-proof.log"])
    native = read("stage330/promotion-native.json")
    a,b = [native["attempts"][key] for key in ("original","candidate")]
    assert a["cases"] == b["cases"] == 5054 and a["executable"] != b["executable"]
    assert a["run"]["log"] == b["run"]["log"] == binding(files["stage330/original-observations.log"])
    return {"constructor_elaboration": "pass under stated diagnostic", "proof_roots": 1,
            "kernel_declarations": 5943, "transitive_axioms": 151, "native_promotion_comparisons": 5054}


if __name__ == "__main__":
    print(verify(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).absolute().parent))
