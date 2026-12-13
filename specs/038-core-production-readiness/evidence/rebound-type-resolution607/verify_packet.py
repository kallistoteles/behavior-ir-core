"""Verify the rebound type resolution and native results."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.rebound-type-resolution607.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage607.tar.xz.part{slot:02d}"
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
            assert member.isfile() and member.name not in files and member.size <= 24 * 1024**2
            files[member.name] = data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files



def verify(folder):
    files = load_bytes(folder)

    def load(name):
        return json.loads(files[name])

    subject = load("subject.json")
    scope = load("scope.json")
    emitted = load("result.json")
    owner = "DirectTypeResolution605"
    assert load("previous/remote-readback.json")["commit"] == "a8680758717f131402fc4c1bbf67f35508760a65"
    assert subject == scope["trial"] == emitted["trial"] and emitted["exit"] == 0
    assert subject["tree"] == "231f1479bb3bc6ebe5558198168d2d570a0b8ade"
    assert scope["start_from"] == ["crate::admit::resolve::resolve_type", "crate::semantic::types::check_type"]
    assert set(scope["exact_sources"]) == {
        "crates/behavior-core/src/admit/mod.rs", "crates/behavior-core/src/wire.rs",
        "crates/behavior-core/src/admit/resolve.rs", "crates/behavior-core/src/semantic/types.rs",
    }
    for path, source in scope["exact_sources"].items():
        raw = files["source/" + path]
        assert binding(raw) == source["binding"]
        assert hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == source["blob"]
    acquisition = load("TypeResolution605-receipt.json")
    assert acquisition["exit"] == 0 and acquisition["stop"] is None
    assert acquisition["input_tree"] == subject["tree"] and acquisition["intermediate"] == emitted["ir"]
    translation = load(owner + "-receipt.json")
    assert translation["exit"] == 0 and translation["stop"] is None
    assert translation["stdout"] == binding(files[owner + ".stdout"])
    for module, pair in load("lean/mount.json").items():
        raw = module + ("_Template" if module.endswith("External") else "") + ".lean"
        assert binding(files["generated/" + raw]) == emitted["products"][raw] == pair["original"]
        assert binding(files[f"lean/project/{owner}/{module}.lean"]) == pair["mounted"]
    actual = files["generated/Funs.lean"].decode()
    mounted = files[f"lean/project/{owner}/Funs.lean"].decode()
    begin = actual.index("def semantic.types.Type.Insts.CoreFmtDisplay.fmt\n")
    body = actual.index("\n  := do\n", begin)
    end = actual.index("\n/-- Trait implementation:", body)
    assert mounted == actual[:begin] + "axiom " + actual[begin + len("def "):body] + "\n" + actual[end:]
    for module in ("NativeWireTypeShape", "NativeWireTypeModel", "NativeWireTypeReporter", "NativeWireTypeResolution"):
        prior = files[f"earlier/proof/project/{module}.lean"].decode()
        expected = (prior.replace("public import OrderedTypedRegistry510.Funs", "public import DirectTypeResolution605.Funs")
                    .replace("public import NativeParameterPrefixModel", "public import TypeResolutionPrimitives")
                    .replace("public import NativeParameterPrefixFold\n", ""))
        path = f"lean/project/{module}.lean"
        assert files[path] == expected.encode()
        compiled = load(f"lean/logs/{module}.json")
        assert compiled["exit"] == 0 and compiled["source"] == binding(files[path])
    roots = load("lean/rebound-axioms.json")
    assert set(roots) == {
        "NativeWireTypeShape.exactShape", "NativeWireTypeReporter.exactRefusal",
        "NativeWireTypeResolution.exactResolve",
    }
    axioms = set().union(*map(set, roots.values()))
    assert axioms.isdisjoint({"admit.resolve.resolve_type", "admit.resolve.err",
                              "semantic.types.check_type", "admit.AdmissionError.new", "sorryAx"})
    for name, code, marker in (
        ("rebound-type-resolution-fresh", 0, b"Fresh default kernel accepted 3 roots"),
        ("rebound-type-resolution-invalid", 1, b"declaration type mismatch, 'NativeWireTypeResolution.exactResolve'"),
    ):
        receipt = load(f"lean/logs/{name}.json")
        log = files[f"lean/logs/{name}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    replayed = {line.removeprefix("Declared axiom in closure ")
                for line in files["lean/logs/rebound-type-resolution-fresh.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms
    native = load("native/type-observation-result.json")
    prior = load("earlier/native/comparison.json")
    build = load("earlier/profile-native-build.json")
    assert native["subject"] == build["subject"] == subject
    assert native["binary"] == build["admission_binary"] and build["admission_build"]["exit"] == 0
    assert native["corpus"] == binding(files["earlier/native/corpus.json"])
    assert native["expected"] == binding(files["earlier/native/expected.json"])
    raw = files["native/type-observations.jsonl"]
    assert native["output"] == binding(raw) == prior["outcomes"]
    assert native["reference"] == prior and native["cases"] == prior["cases"] == 68
    expected = load("earlier/native/expected.json")
    seen = set()
    for row in map(json.loads, raw.splitlines()):
        path = row["path"]
        assert path not in seen
        seen.add(path)
        for form in ("text_admission", "wire_admission"):
            observation = row[form]
            report = json.loads(observation["report"])
            assert report["errors"] == expected[path]
            assert report["ok"] == (observation["module_debug"] is not None) == (not expected[path])
    assert seen == expected.keys() and native["counts"]["accepted"] == 22
    declaration = load("declaration/result.json")
    declaration_scope = load("declaration/scope.json")
    declaration_input = load("declaration/DeclarationResolution606-receipt.json")
    declaration_output = load("declaration/DirectDeclarationResolution606-receipt.json")
    assert declaration["trial"] == declaration_scope["trial"] == subject
    assert declaration_scope["start_from"] == ["crate::admit::admit_wire", "crate::admit::resolve::declarations"]
    assert "crate::admit::resolve::declarations" not in declaration_scope["opaque"]
    assert declaration_input["exit"] == 0 and declaration_input["intermediate"] == declaration["ir"]
    assert declaration["exit"] == declaration_output["exit"] == 2 and declaration["products"] == {}
    failure = files["declaration/DirectDeclarationResolution606.stdout"]
    assert declaration_output["stdout"] == binding(failure)
    assert b"core/src/iter/traits/iterator.rs" in failure and b"SymbolicToPureTypes.ml" in failure
    print("Verified rebound type proof, three fresh roots, 68 native observations and declaration extraction receipt.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
