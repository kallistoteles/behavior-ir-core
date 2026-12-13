"""Verify direct derived and constraint decoding on the explicit callback candidate."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.expression-declarations576.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage576.tar.xz.part{slot:02d}"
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

    scope = load("scope.json")
    result = load("result.json")
    subject = load("subject.json")
    extraction = load("ModuleWithDerivedAndConstraints576-receipt.json")
    assert result["trial"] == scope["trial"] == subject
    assert subject["base"] == "a8f819ba25fdcc51dea9aab088058f0d146498bd"
    assert subject["commit"] == "c41dbae39114b755df4d5db24cf307be44157616"
    assert subject["tree"] == extraction["input_tree"] == "1d3a1c56aec5e38c7e0ec1c086f28690de0cdfe8"
    assert result["exit"] == extraction["exit"] == 0 and extraction["stop"] is None
    ir = files["DirectModuleWithDerivedAndConstraints576.llbc"]
    assert binding(ir) == result["ir"] == extraction["intermediate"]
    assert scope["start_from"] == ["crate::admit::admit", "crate::admit::validate_command_wire_limits"]
    translated = json.loads(ir)["translated"]
    assert translated["options"]["start_from"] == scope["start_from"]
    assert translated["options"]["opaque"] == scope["opaque"]
    actual = {"crate::wire::decode_module_derived", "crate::wire::decode_module_constraints"}
    assert actual.isdisjoint(scope["opaque"])
    assert {"crate::wire::decode_param", "crate::wire::decode_expr", "crate::wire::decode_type"} <= set(scope["opaque"])
    wire = subject["source"]["path"]
    for path, bounds in scope["exact_sources"].items():
        [row] = [row for row in translated["files"] if row and row["crate_name"] == "behavior_core"
                 and row["name"].get("Local") == path]
        data = row["contents"].encode()
        assert binding(data) == bounds["binding"]
        if path == wire:
            assert bounds["binding"] == subject["source"]["binding"]
            assert data.count(b'let params = decode_list(d.arr("params")?, &params_path, |value, path|') == 1
    for name, pair in load("lean/mount.json").items():
        raw = name + ("_Template" if name.endswith("External") else "") + ".lean"
        assert pair["original"] == result["products"][raw] == binding(files["generated/" + raw])
        mounted = "lean/project/DirectModuleWithDerivedAndConstraints576/" + name + ".lean"
        assert pair["mounted"] == binding(files[mounted])
    roots = load("lean/axioms.json")
    assert set(roots) == {"ExpressionDeclarations.freshSlots", "ExpressionDeclarations.exactIdentifier",
                          "ConstraintDeclarations.exactEntry", "ConstraintDeclarations.exact",
                          "DerivedDeclarations.exactParameter", "DerivedDeclarations.exactEntry",
                          "DerivedDeclarations.exact"}
    axioms = set().union(*map(set, roots.values()))
    assert axioms.isdisjoint({"sorryAx", "wire.Obj.get", "wire.Obj.new",
                              "wire.decode_module_constraints", "wire.decode_module_derived"})
    for name, code, marker in (
        ("expression-declarations-fresh-replay", 0, b"Fresh default kernel accepted 7 roots"),
        ("expression-declarations-invalid-proof", 1, b"declaration type mismatch, 'DerivedDeclarations.exact'"),
        ("expression-declarations-mutated-kind", 1, b"DerivedKind"),
    ):
        receipt = load(f"lean/logs/{name}.json")
        log = files[f"lean/logs/{name}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    replayed = {line.removeprefix("Declared axiom in closure ")
                for line in files["lean/logs/expression-declarations-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms
    native = load("native/result.json")
    assert native["subjects"]["candidate"]["subject"] == subject
    assert native["subjects"]["baseline"]["subject"]["commit"] == subject["base"]
    assert native["cases"] == 96 and native["exact_first_refusals"] == 82
    assert files["native/baseline.jsonl"] == files["native/candidate.jsonl"]
    assert len(files["native/candidate.jsonl"].splitlines()) == 96
    assert native["corpus"] == binding(files["native/declarations.json"])
    comparison = load("native/native-result.json")
    previous = load("previous-native.json")
    assert comparison["subject"] == subject and previous["subject"]["commit"] == subject["base"]
    assert comparison["graphs"] == previous["graphs"] == 65536
    assert comparison["graph_run"]["exit"] == 0 and comparison["graph_run"]["log"] == previous["graph_run"]["log"]
    assert comparison["build"]["exit"] == 0
    assert sum(value["cases"] for value in comparison["matrices"].values()) == 1752
    for label, row in comparison["matrices"].items():
        assert row["run"]["exit"] == 0 and row["run"]["log"] == previous["matrices"][label]["run"]["log"]
    clippy = load("native/receipts/locked-clippy.json")
    assert clippy["exit"] == 0 and "-D" in clippy["argv"] and "warnings" in clippy["argv"]
    assert clippy["log"] == binding(files["native/receipts/locked-clippy.log"])
    print("Verified the exact callback candidate, seven proof roots and both native comparison sets.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
