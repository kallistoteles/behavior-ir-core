"""Verify direct invariant decoding, stable partition and exact native observations."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.invariant-section580.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage580.tar.xz.part{slot:02d}"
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
    extraction = load("ModuleWithInvariantEagerLookup580-receipt.json")
    assert result["trial"] == scope["trial"] == subject
    assert subject["base"] == "b5103c105136ae8b3ec29496ffab57addeabeedc"
    assert subject["commit"] == "a4a26247c32c06f9a6f268862b1dda8ce4534f74"
    assert subject["tree"] == extraction["input_tree"] == "e488df7a89b628867c275e97495b8d06869170a8"
    assert result["exit"] == extraction["exit"] == 0 and extraction["stop"] is None
    ir = files["DirectModuleWithInvariantEagerLookup580.llbc"]
    assert binding(ir) == result["ir"] == extraction["intermediate"]
    assert scope["start_from"] == ["crate::admit::admit", "crate::admit::validate_command_wire_limits"]
    translated = json.loads(ir)["translated"]
    assert translated["options"]["start_from"] == scope["start_from"]
    assert translated["options"]["opaque"] == scope["opaque"]
    assert "crate::wire::decode_module_invariants" not in scope["opaque"]
    assert {"crate::wire::WExpr", "crate::wire::decode_expr"} <= set(scope["opaque"])
    for path, bounds in scope["exact_sources"].items():
        [row] = [row for row in translated["files"] if row and row["crate_name"] == "behavior_core"
                 and row["name"].get("Local") == path]
        data = row["contents"].encode()
        assert binding(data) == bounds["binding"]
        if path == subject["source"]["path"]:
            assert bounds["binding"] == subject["source"]["binding"]
            assert data.count(b'let global = i.map.get("entity").is_none() & i.map.get("param").is_none();') == 1
    for name, pair in load("lean/mount.json").items():
        raw = name + ("_Template" if name.endswith("External") else "") + ".lean"
        assert pair["original"] == result["products"][raw] == binding(files["generated/" + raw])
        mounted = "lean/project/DirectModuleWithInvariantEagerLookup580/" + name + ".lean"
        assert pair["mounted"] == binding(files[mounted])
    roots = load("lean/axioms.json")
    assert set(roots) == {
        "InvariantScope.lookupAfterConsume", "InvariantScope.selectedAfterConsume",
        "InvariantScope.legacyProbes", "InvariantScope.directProbes", "InvariantScope.globalClosure",
        "InvariantScope.localClosure", "InvariantOrder.stable", "InvariantOrder.preservesFirstRefusal",
        "InvariantEntries.exact", "InvariantPartition.exact", "InvariantSection.exact", "InvariantSection.consumed",
    }
    axioms = set().union(*map(set, roots.values()))
    assert axioms.isdisjoint({"sorryAx", "wire.Obj.get", "wire.Obj.opt", "wire.Obj.new",
                              "wire.decode_module_invariants", "wire.decode_module_invariants_loop",
                              "alloc.vec.into_iter.IteratorIntoIter.next"})
    for name, code, marker in (
        ("invariant-section-fresh-replay", 0, b"Fresh default kernel accepted 12 roots"),
        ("invariant-section-invalid-proof", 1, b"declaration type mismatch, 'InvariantSection.exact'"),
        ("invariant-section-mutated-key", 1, b"checks"),
    ):
        receipt = load(f"lean/logs/{name}.json")
        log = files[f"lean/logs/{name}.log"]
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker in log
    replayed = {line.removeprefix("Declared axiom in closure ")
                for line in files["lean/logs/invariant-section-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms
    for label, source_tree in (("original", "1d3a1c56aec5e38c7e0ec1c086f28690de0cdfe8"),
                               ("short-circuit", subject["base_tree"])):
        previous = load("attempts/" + label + "-result.json")
        receipt = load("attempts/" + label + "-emitter.json")
        capture = files["attempts/" + label + "-emitter.stdout"]
        assert previous["trial"]["tree"] == source_tree and previous["exit"] == receipt["exit"] == 2
        assert receipt["stdout"] == binding(capture)
        assert b"Could not match the contexts" in capture
    mid = load("attempts/short-circuit-native.json")
    native = load("native/invariant-result.json")
    assert native["subject"] == subject and mid["subject"]["commit"] == subject["base"]
    assert native["cases"] == mid["cases"] == 130
    assert native["exact_refusals"] == mid["exact_refusals"] == 72
    assert native["ordered_products"] == mid["ordered_products"] == 58
    candidate = "native/receipts/candidate-invariant-observations.jsonl"
    baseline = "native/receipts/baseline-invariant-observations.jsonl"
    assert files[candidate] == files[baseline] == files["attempts/original-invariant-observations.jsonl"]
    assert len(files[candidate].splitlines()) == 130
    assert native["corpus"] == mid["corpus"] == binding(files["native/invariant-cases.json"])
    comparison = load("native/native-result.json")
    previous = load("attempts/short-circuit-regression.json")
    assert comparison["subject"] == subject and previous["subject"] == mid["subject"]
    assert comparison["graphs"] == previous["graphs"] == 65536
    assert comparison["graph_run"]["exit"] == 0 and comparison["graph_run"]["log"] == previous["graph_run"]["log"]
    assert comparison["build"]["exit"] == 0
    assert sum(value["cases"] for value in comparison["matrices"].values()) == 1752
    for label, row in comparison["matrices"].items():
        assert row["run"]["exit"] == 0 and row["run"]["log"] == previous["matrices"][label]["run"]["log"]
    clippy = load("native/receipts/locked-clippy.json")
    assert clippy["exit"] == 0 and "-D" in clippy["argv"] and "warnings" in clippy["argv"]
    assert clippy["log"] == binding(files["native/receipts/locked-clippy.log"])
    print("Verified the exact invariant source, 12 proof roots and 130 focused wire/admission observations.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
