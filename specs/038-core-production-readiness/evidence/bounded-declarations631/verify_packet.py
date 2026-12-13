"""Verify the bounded declaration proofs and the native layout observations."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.bounded-declarations631.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage631.tar.xz.part{slot:02d}"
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

    def git_blob(data):
        return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()

    def check_run(directory, name, exit_code, marker=b""):
        receipt = load(f"{directory}/{name}.json")
        log = files[f"{directory}/{name}.log"]
        assert receipt["exit"] == exit_code and receipt["log"] == binding(log) and marker in log
        return receipt

    previous = load("previous/remote-readback.json")
    assert previous["commit"] == "0761a888add1495c1deb8c1a9358618fdfd9ac24" and previous["byte_equal_files"] == 7
    previous_files = load("previous/publication/archive-index.json")["files"]
    for path in ("subject.json", "scope.json", "result.json", "source/crates/behavior-core/src/admit/resolve.rs"):
        name = f"subject/{path}"
        assert binding(files[name]) == previous_files[name]
    subject = load("subject/subject.json")
    assert subject["tree"] == "b5aad2564a6825696806a0593fcfb8cc2a488465"
    scope = load("subject/scope.json")
    emitted = load("subject/result.json")
    assert scope["trial"] == emitted["trial"] == subject and emitted["exit"] == 0
    assert scope["start_from"] == ["crate::admit::admit_wire", "crate::admit::resolve::declarations"]
    for path, digest in scope["exact_sources"].items():
        data = files["subject/source/" + path]
        assert digest == {"blob": git_blob(data), "binding": binding(data)}
    wire = files["subject/source/crates/behavior-core/src/wire.rs"]
    gate = wire[wire.index(b"pub(crate) fn checked_wire_lengths"):wire.index(b"fn array_child_wire_path")]
    assert b"u32::try_from(n)" in gate and b"check(a.len())" in gate and b"checked_wire_lengths(child" in gate
    acquisition = load("subject/DeclarationResolution622-receipt.json")
    assert acquisition["exit"] == 0 and acquisition["input_tree"] == subject["tree"]
    assert acquisition["intermediate"] == emitted["ir"]
    translation = load("subject/DirectDeclarationResolution622-receipt.json")
    assert translation["exit"] == 0 and translation["stdout"] == binding(files["subject/DirectDeclarationResolution622.stdout"])
    mount = load("subject/lean/mount.json")
    for stage in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        name = stage + ("_Template" if stage.endswith("External") else "") + ".lean"
        assert mount[stage]["original"] == emitted["products"][name] == binding(files[f"subject/generated/{name}"])
        verified = check_run("subject/lean/logs", f"{stage}-escaped-diagnostic", 0)
        assert mount[stage]["mounted"] == verified["source"]
        assert verified["source"] == binding(files[f"subject/lean/project/DirectDeclarationResolution622/{stage}.lean"])

    roots = load("proof/axioms.json")
    assert set(roots) == {
        "BoundedRegistryPasses.exactEntityInput", "BoundedRegistryPasses.exactCommandInput",
        "BoundedRegistryPasses.exactGuard", "BoundedRegistryPasses.exactDeclarations",
        "BoundedRegistryPasses.exactWhenBounded", "DeclarationBudget.fold", "DeclarationBudget.nominalStep",
        "DeclarationBudget.namespaceItem", "WireDeclarationBudget.prefixFits", "WireDeclarationBudget.exact",
        "WireDeclarationBudget.chargeBound", "WireDeclarationBudget.perArrayDoesNotImplyAggregateRoom",
        "BudgetedPublicAdmission.exact", "ResidentWireLayout.room", "ResidentWireLayout.exactPublic",
    }
    axioms = set().union(*map(set, roots.values()))
    assert "sorryAx" not in axioms and not any(name.startswith("admit.resolve.declarations_loop") for name in axioms)
    for name in ("BoundedRegistryPasses", "DeclarationBudget", "WireDeclarationBudget", "BudgetedPublicAdmission",
                 "ResidentWireLayout", "BoundedRegistryChecks"):
        assert check_run("proof/logs", name, 0)["source"] == binding(files[f"proof/project/{name}.lean"])
    check_run("proof/logs", "bounded-registries-fresh-replay", 0, b"Fresh default kernel accepted 15 roots")
    check_run("proof/logs", "bounded-registries-invalid-proof", 1,
              b"declaration type mismatch, 'ResidentWireLayout.exactPublic'")
    replayed = {line.removeprefix("Declared axiom in closure ") for line in
                files["proof/logs/bounded-registries-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms

    result = load("native/budget-result.json")
    build = load("subject/native/native-result.json")
    assert result["subject"] == build["subject"] == subject
    assert result["build_argv"][:-3] == build["admission_build"]["argv"][:-3]
    assert result["build_input"] == binding(files["native/declaration_budget.rs"])
    assert result["input"] == binding(files["native/budget-corpus.json"])
    observed = files["native/budget-observed.jsonl"]
    assert result["output"] == binding(observed)
    corpus = []
    expected = {}
    for bundle in result["fixture_sources"]:
        group = bundle["group"]
        input_name = f"frozen/{group}/corpus.json"
        expected_name = f"frozen/{group}/expected.json"
        assert binding(files[input_name]) == bundle["input"] and binding(files[expected_name]) == bundle["expected"]
        stored = load(expected_name)
        for row in load(input_name):
            path = group + "/" + row["path"]
            assert path not in expected
            corpus.append({"path": path, "text": row["text"]})
            reference = stored[row["path"]]
            if isinstance(reference, dict) and "decode" in reference:
                expected[path] = {"decode_error": reference["decode"]["wire"]}
                continue
            doc = json.loads(row["text"])
            sections = ("enums", "nominals", "entities", "derived", "invariants", "constraints", "actions", "reads", "commands")
            catalogue = sum(map(len, (doc.get(section, []) for section in sections)))
            enum_charge = 2 * len(doc["enums"])
            nominal_ops = sum(len(nominal.get("ops", [])) for nominal in doc["nominals"])
            entity_fields = sum(len(entity["fields"]) for entity in doc["entities"])
            command_fields = sum(len(command["fields"]) for command in doc.get("commands", []))
            nodes = catalogue + nominal_ops + entity_fields + command_fields
            charge = (2 * catalogue + enum_charge + nominal_ops + 3 * len(doc["nominals"]) + len(doc["entities"])
                      + entity_fields + 3 * command_fields + len(doc.get("commands", [])))
            assert 0 <= charge <= 5 * nodes
            expected[path] = {"nodes": str(nodes), "charge": str(charge), "room": True, "limit": str(2**64 - 1)}
    assert corpus == load("native/budget-corpus.json") and expected == load("native/budget-expected.json")
    seen = set()
    layouts = 0
    minimums = []
    for row in map(json.loads, observed.splitlines()):
        path = row.pop("path")
        assert path not in seen
        seen.add(path)
        layout = row.pop("layout", None)
        assert row == expected[path]
        if "nodes" in row:
            layouts += 1
            nodes = int(row["nodes"])
            stride = layout["smallest_element"]
            assert layout["disjoint"] and 8 * nodes <= int(layout["initialized_bytes"]) <= 2**64
            if nodes:
                assert stride >= 8 and 0 < layout["allocated_vectors"] <= nodes
                minimums.append(stride)
            else:
                assert stride is None and layout["allocated_vectors"] == 0
        else:
            assert layout is None
    assert seen == expected.keys()
    assert result["disjoint_layouts"] == result["decoded"] == layouts == 104
    assert result["decode_refusals"] == len(seen) - layouts == 3
    assert result["smallest_observed_element"] == min(minimums) == 24
    print("Verified 15 fresh roots, 104 typed counts and disjoint layouts, and 3 pinned decoder refusals.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
