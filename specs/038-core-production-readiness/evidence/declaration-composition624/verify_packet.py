"""Verify declaration proofs, the Rust gate control and native regression receipts."""

import hashlib
import io
import re
import json
from pathlib import Path
import tarfile

FORMAT = "core038.declaration-composition624.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage624.tar.xz.part{slot:02d}"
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

    assert load("previous/remote-readback.json")["commit"] == "b0ae87835ac2b0a32e9a4c08c657c459bcb6efc0"
    subject = load("subject/subject.json")
    control = load("control/subject.json")
    assert subject["tree"] == "b5aad2564a6825696806a0593fcfb8cc2a488465"
    assert control["base"] == subject["commit"] and control["base_tree"] == subject["tree"]
    assert control["tree"] != subject["tree"]
    owner = "DirectDeclarationResolution622"
    stages = ("TypesExternal", "Types", "FunsExternal", "Funs")
    for role, expected in (("subject", subject), ("control", control)):
        scope, translation = load(f"{role}/scope.json"), load(f"{role}/result.json")
        assert expected == scope["trial"] == translation["trial"] and translation["exit"] == 0
        assert scope["start_from"] == ["crate::admit::admit_wire", "crate::admit::resolve::declarations"]
        capture = load(f"{role}/DeclarationResolution622-receipt.json")
        assert capture["exit"] == 0 and capture["input_tree"] == expected["tree"]
        assert capture["intermediate"] == translation["ir"]
        emission = load(f"{role}/{owner}-receipt.json")
        assert emission["exit"] == 0 and emission["stdout"] == binding(files[f"{role}/{owner}.stdout"])
        for path, digest in scope["exact_sources"].items():
            current = files[f"{role}/source/{path}"]
            assert digest == {"blob": git_blob(current), "binding": binding(current)}
        path = expected["source"]["path"]
        assert expected["source"] == {"path": path, **scope["exact_sources"][path]}
        for stage in stages:
            name = stage + ("_Template" if stage.endswith("External") else "") + ".lean"
            raw = files[f"{role}/generated/{name}"]
            assert binding(raw) == translation["products"][name]
            mount = load(f"{role}/lean/mount.json")[stage]
            assert mount["original"] == binding(raw)
            if role == "subject":
                prefix = "proof"
                receipt = check_run("proof/logs", f"{owner}-{stage}", 0)
            else:
                prefix = "control/lean"
                receipt = check_run("control/lean/logs", f"{stage}-escaped-diagnostic", 0)
            mounted = files[f"{prefix}/project/{owner}/{stage}.lean"]
            assert receipt["source"] == mount["mounted"] == binding(mounted)

    path = subject["source"]["path"]
    source = files[f"subject/source/{path}"]
    changed = files[f"control/source/{path}"]
    before = b"if !errs.is_empty() {\n        return decls;"
    after = b"if errs.is_empty() {\n        return decls;"
    assert source.count(before) == 1 and changed == source.replace(before, after)
    for path in load("subject/scope.json")["exact_sources"]:
        if path != subject["source"]["path"]:
            assert files[f"subject/source/{path}"] == files[f"control/source/{path}"]
    proof = files["proof/project/DeclarationComposition.lean"]
    assert files["control/lean/project/DeclarationComposition.lean"] == proof
    assert check_run("proof/logs", "DeclarationComposition", 0)["source"] == binding(proof)
    bad = check_run("control/lean/logs", "DeclarationComposition", 1, b"error: unsolved goals")
    assert bad["source"] == binding(proof) and "product" not in bad
    assert b"namespaceErrors" in files["control/lean/logs/DeclarationComposition.log"]
    assert b"passes.commands" in files["control/lean/logs/DeclarationComposition.log"]

    roots = load("replay/axioms.json")
    assert set(roots) == {
        "NativeWireTypeResolution.exactResolve", "NominalOperations.exact", "PublicNamespace.exact",
        "PublicNamespaceOrder.exact", "EntityFieldProducts.exactNameScan", "EntityFieldProducts.exactWireReference",
        "EntityFieldProducts.exactTypeExclusion", "EntityFieldProducts.exactRecord", "EntityFieldAdmission.exact",
        "DeclarationComposition.exact", "DeclarationComposition.throughAdmission",
    }
    axioms = set().union(*map(set, roots.values()))
    actual = files["subject/generated/Funs.lean"]
    for entry in ("admit.resolve.admit_entity_field", "admit.resolve.declarations", "admit.admit_wire",
                  *(f"admit.resolve.declarations_loop{i}" for i in range(11))):
        assert f"def {entry}\n".encode() in actual and entry not in axioms
    assert "sorryAx" not in axioms
    field = check_run("proof/logs", "EntityFieldAdmission", 0)
    assert field["source"] == binding(files["proof/project/EntityFieldAdmission.lean"])
    check_run("proof/logs", "declarations-fresh-replay", 0, b"Fresh default kernel accepted 11 roots")
    check_run("proof/logs", "declarations-invalid-proof", 1,
              b"declaration type mismatch, 'DeclarationComposition.exact'")
    replayed = {line.removeprefix("Declared axiom in closure ") for line in
                files["proof/logs/declarations-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms

    regression = load("native/native-result.json")
    assert regression["subject"] == subject and regression["build"]["exit"] == 0
    assert regression["graphs"] == 65536 and regression["graph_run"]["exit"] == 0
    assert sum(cell["cases"] for cell in regression["matrices"].values()) == 1752
    assert all(cell["run"]["exit"] == 0 for cell in regression["matrices"].values())
    check_run("native/receipts", "locked-clippy", 0)

    for label, recorded, original, baseline, count, refusals in (
        ("entity-fields", "entity-fields-candidate.json", "entity-fields-reference.json",
         ("entity-fields-candidate.jsonl", "entity-fields-reference.jsonl"), 38, 27),
        ("nominal-operations", "nominal-operations-candidate.json", "nominal-operations-reference.json",
         ("nominal-operations-candidate.jsonl", "nominal-operations-reference.jsonl"), 126, 14),
        ("public-names", "public-names-result.json", "reference-public-names.json",
         ("current-public-names.jsonl", "previous-public-names.jsonl"), 60, 58),
    ):
        result, ref = load(f"native/{recorded}"), load(f"native/{original}")
        assert result.get("source", result.get("subject")) == subject and result["binary"] == regression["admission_binary"]
        log, reference = (files[f"native/receipts/{part}"] for part in baseline)
        assert log == reference and ref["output"] == result["output"] == binding(log)
        corpus = files[f"native/{label}-corpus.json"]
        expected = load(f"native/{label}-expected.json")
        masks = {}
        if label == "nominal-operations":
            masks = {path: value["bitset"] for path, value in expected.items() if value["bitset"] is not None}
            expected = {path: value["errors"] for path, value in expected.items()}
        assert ref["input"] == binding(corpus)
        assert len(json.loads(corpus)) == len(expected) == count and sum(bool(row) for row in expected.values()) == refusals
        paths = set()
        identities = {}
        for row in map(json.loads, log.splitlines()):
            path = row["path"]
            assert path not in paths
            paths.add(path)
            for route in ("text_admission", "wire_admission"):
                observation = row[route]
                report = json.loads(observation["report"])
                assert report["errors"] == expected[path]
                assert report["ok"] == (observation["module_debug"] is not None) == (not expected[path])
                if path in masks:
                    digest = report["items"]["nominal:Measure"]
                    assert identities.setdefault(masks[path], digest) == digest
        assert paths == expected.keys()
        if masks:
            assert len(set(identities.values())) == len(identities) == 16

    product = load("native/command-products-result.json")
    assert product["subject"] == subject and product["tests"] == 54
    assert product["lock"] == binding(files["subject/source/Cargo.lock"])
    log = files["native/receipts/locked-command-products.log"]
    assert product["receipt"]["exit"] == 0 and product["receipt"]["log"] == binding(log)
    assert sum(map(int, re.findall(rb"test result: ok\. (\d+) passed; 0 failed; 0 ignored;", log))) == 54
    print("Verified 11 fresh Lean roots, two negative controls, 224 directed observations and 54 command tests.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
