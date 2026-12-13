"""Verify the the nominal operation fold and complete native observations."""

import hashlib
import io
import re
import json
from pathlib import Path
import tarfile

FORMAT = "core038.namespace-command-products623.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage623.tar.xz.part{slot:02d}"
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

    assert load("previous/remote-readback.json")["commit"] == "0550c714e89dd44694fc67ae61247f8124566651"
    subject = load("proof/subject.json")
    scope = load("proof/scope.json")
    emitted = load("proof/result.json")
    assert subject == scope["trial"] == emitted["trial"] and emitted["exit"] == 0
    assert subject["tree"] == "4ccd09386d847672c2831205e60fd571f0f9944d"
    assert "crate::admit::resolve::validate_public_item_names" in scope["start_from"]
    current = files["nominal-source/resolve.rs"]
    previous = files["namespace-source/resolve.rs"]
    assert binding(current) == subject["source"]["binding"]
    assert git_blob(current) == subject["source"]["blob"]
    assert git_blob(previous) == load("namespace/subject.json")["source"]["blob"]
    section = b"fn validate_public_item_name("
    end = b"\npub(crate) fn declarations("
    current_scan = current[current.index(section):current.index(b"\nfn parse_nominal_operations(")].strip()
    previous_scan = previous[previous.index(section):previous.index(end)].strip()
    assert current_scan == previous_scan
    owner = "DirectNominalNamespace612"
    translation = load(f"proof/{owner}-receipt.json")
    assert translation["exit"] == 0 and translation["stdout"] == binding(files[f"proof/{owner}.stdout"])
    for part in ("Funs", "Types", "FunsExternal", "TypesExternal"):
        receipt = load(f"proof/lean/logs/{owner}-{part}.json")
        name = part + ("_Template" if part.endswith("External") else "") + ".lean"
        assert receipt["exit"] == 0 and receipt["source"] == binding(files[f"proof/generated/{name}"]) == emitted["products"][name]
    for name, label in (("PublicNamespace", "PublicNamespace-step-exact-3"),
                        ("PublicNamespaceOrder", "PublicNamespaceOrder-exact-root")):
        compiled = load(f"proof/lean/logs/{label}.json")
        assert compiled["exit"] == 0 and compiled["source"] == binding(files[f"proof/lean/project/{name}.lean"])
    names = {"PublicNamespace.exact", "PublicNamespaceOrder.exactScan", "PublicNamespaceOrder.exact"}
    roots = load("proof/lean/namespace-axioms.json")
    assert set(roots) == names
    axioms = set().union(*map(set, roots.values()))
    actual = files["proof/generated/Funs.lean"]
    for entry in ("admit.resolve.validate_public_item_name", "admit.resolve.validate_public_item_names",
                  *(f"admit.resolve.validate_public_item_names_loop{number}" for number in range(10))):
        assert f"def {entry}\n".encode() in actual and entry not in axioms
    assert "sorryAx" not in axioms
    for label, exit_code, marker in (
        ("public-namespace-fresh-replay", 0, b"Fresh default kernel accepted 3 roots"),
        ("public-namespace-invalid-proof", 1, b"declaration type mismatch, 'PublicNamespaceOrder.exact'"),
        ("namespace-order-original", 0, b""),
        ("namespace-order-reordered", 1, b"global_invariants"),
    ):
        receipt = load(f"proof/lean/logs/{label}.json")
        log = files[f"proof/lean/logs/{label}.log"]
        assert receipt["exit"] == exit_code and receipt["log"] == binding(log) and marker in log
    replayed = {line.removeprefix("Declared axiom in closure ")
                for line in files["proof/lean/logs/public-namespace-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms
    assert b"unknownIdentifier" not in files["proof/lean/logs/namespace-order-reordered.log"]

    def compare_native(folder, corpus, expected_doc, result, raw, cases, refusals):
        prefix = folder + "/native/"
        assert result["input"] == binding(files[prefix + corpus])
        assert result["output"] == binding(raw)
        assert len(load(prefix + corpus)) == len(expected_doc) == result["cases"] == cases
        paths = set()
        errors = 0
        for row in map(json.loads, raw.splitlines()):
            path = row["path"]
            assert path not in paths
            paths.add(path)
            expected = expected_doc[path]
            errors += bool(expected)
            for route in ("text_admission", "wire_admission"):
                observation = row[route]
                report = json.loads(observation["report"])
                assert report["errors"] == expected
                assert report["ok"] == (observation["module_debug"] is not None) == (not expected)
        assert paths == expected_doc.keys() and errors == result["refusals"] == refusals

    previous = load("namespace/native/reference-public-names.json")
    namespace = load("namespace/native/public-names-result.json")
    assert namespace["reference"] == previous and namespace["subject"] == load("namespace/subject.json")
    assert namespace["output"] == previous["output"] and namespace["exact"]
    assert namespace["binary"] == load("namespace/native/native-result.json")["admission_binary"]
    compare_native("namespace", "public-names-corpus.json", load("namespace/native/public-names-expected.json"),
                   previous, files["namespace/native/receipts/current-public-names.jsonl"], 60, 58)

    field = load("fields/native/entity-fields-candidate.json")
    before = load("fields/native/entity-fields-reference.json")
    assert field["source"] == load("fields/subject.json")
    assert field["binary"] == load("fields/native/native-result.json")["admission_binary"]
    assert field["output"] == before["output"] and field["expectations"] == before["expectations"]
    assert field["expectations"] == binding(files["fields/native/entity-fields-expected.json"])
    compare_native("fields", "entity-fields-corpus.json", load("fields/native/entity-fields-expected.json"),
                   field, files["fields/native/receipts/entity-fields-candidate.jsonl"], 38, 27)

    command = load("command/subject.json")
    command_scope = load("command/scope.json")
    assert command["tree"] == "958a61ab49007a7fb78c0aec39d53125e1295494"
    assert command == command_scope["trial"]
    for path in command["changed"]:
        content = files["command/source/" + path]
        pin = command_scope["exact_sources"][path]
        assert pin["blob"] == git_blob(content) and pin["binding"] == binding(content)
    product = load("command/native/command-products-result.json")
    assert product["subject"] == command and product["tests"] == 54
    assert product["lock"] == binding(files["command/source/Cargo.lock"])
    log = files["command/native/receipts/locked-command-products.log"]
    assert product["receipt"]["exit"] == 0 and product["receipt"]["log"] == binding(log)
    assert sum(map(int, re.findall(rb"test result: ok\. (\d+) passed; 0 failed; 0 ignored;", log))) == 54

    for folder_name, target in (("fields", field["source"]), ("command", command)):
        regression = load(f"{folder_name}/native/native-result.json")
        assert regression["subject"] == target
        assert regression["graphs"] == 65536 and regression["graph_run"]["exit"] == 0
        assert sum(cell["cases"] for cell in regression["matrices"].values()) == 1752
        assert all(cell["run"]["exit"] == 0 for cell in regression["matrices"].values())
        clippy = load(f"{folder_name}/native/receipts/locked-clippy.json")
        assert clippy["exit"] == 0 and clippy["log"] == binding(files[f"{folder_name}/native/receipts/locked-clippy.log"])

    result = load("command/result.json")
    diagnosis = files["command/DirectDeclarationResolution619.stdout"]
    assert result["trial"] == command and result["exit"] == 2 and result["products"] == {}
    assert b"could not find the information for item 'collect'" in diagnosis
    assert load("command/DirectDeclarationResolution619-receipt.json")["stdout"] == binding(diagnosis)
    print("Verified three fresh namespace roots, 98 complete native comparisons and 54 command compatibility tests.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
