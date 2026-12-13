"""Verify the entity and read registry proofs, native control and independent identities."""

import hashlib
import io
import re
import json
from pathlib import Path
import tarfile

FORMAT = "core038.semantic-registries626.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage626.tar.xz.part{slot:02d}"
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
    assert previous["commit"] == "41ad75fb7dd8ad8fdae5c2241740c25c00e0cbd0" and previous["byte_equal_files"] == 7
    parent_index = load("previous/publication/archive-index.json")
    assert parent_index["format"] == "core038.declaration-composition624.v1"
    for path in ("subject.json", "scope.json", "result.json", "source/crates/behavior-core/src/admit/resolve.rs"):
        assert binding(files["subject/" + path]) == parent_index["files"]["subject/" + path]

    subject = load("subject/subject.json")
    control = load("control/subject.json")
    assert subject["tree"] == "b5aad2564a6825696806a0593fcfb8cc2a488465"
    assert control["tree"] == "933b41908fef2e1fca150e815c1e742e2db8cfbb"
    assert control["base"] == subject["commit"] and control["base_tree"] == subject["tree"]
    current = files["subject/source/" + subject["source"]["path"]]
    variant = files["control/source/" + control["source"]["path"]]
    original = b"if entities.contains_key(&e.name) {"
    assert current.count(original) == 1
    assert variant == current.replace(original, b"if entities.contains_key(&e.name) && e.fields.is_empty() {")
    expected = load("subject/scope.json")["exact_sources"]
    capture = load("control/scope.json")
    assert capture["trial"] == control and capture["start_from"] == ["crate::admit::admit_wire", "crate::admit::resolve::declarations"]
    for path, digest in capture["exact_sources"].items():
        data = files["control/source/" + path]
        assert digest == {"blob": git_blob(data), "binding": binding(data)}
        if path != subject["source"]["path"]:
            assert digest == expected[path]
    emitted = load("control/result.json")
    assert emitted["trial"] == control and emitted["exit"] == 0
    acquisition = load("control/DeclarationResolution622-receipt.json")
    assert acquisition["exit"] == 0 and acquisition["input_tree"] == control["tree"]
    assert acquisition["intermediate"] == emitted["ir"]
    translation = load("control/DirectDeclarationResolution622-receipt.json")
    assert translation["exit"] == 0 and translation["stdout"] == binding(files["control/DirectDeclarationResolution622.stdout"])
    mount = load("control/lean/mount.json")
    for stage in ("TypesExternal", "Types", "FunsExternal", "Funs"):
        name = stage + ("_Template" if stage.endswith("External") else "") + ".lean"
        assert mount[stage]["original"] == emitted["products"][name] == binding(files[f"control/generated/{name}"])
        receipt = check_run("control/lean/logs", f"{stage}-escaped-diagnostic", 0)
        assert mount[stage]["mounted"] == receipt["source"]
    assert mount["Funs"]["mounted"] == binding(files["control/lean/project/DirectDeclarationResolution622/Funs.lean"])
    patched = files["control/generated/Funs.lean"]
    section = patched[patched.index(b"def admit.resolve.declarations_loop3.body\n"):
                      patched.index(b"def admit.resolve.declarations_loop3\n")]
    assert b"alloc.vec.Vec.is_empty e.fields" in section and b"BTreeMap.contains_key" in section

    registry = files["proof/project/EntityRegistry.lean"]
    assert registry == files["control/lean/project/EntityRegistry.lean"]
    assert check_run("proof/logs", "EntityRegistry", 0)["source"] == binding(registry)
    assert check_run("proof/logs", "ReadNameRegistry", 0)["source"] == binding(files["proof/project/ReadNameRegistry.lean"])
    for name in ("EntityFieldSequence", "EntityDeclaration"):
        assert check_run("entity/logs", name, 0)["source"] == binding(files[f"entity/project/{name}.lean"])
        assert check_run("control/lean/logs", name, 0)["source"] == binding(files[f"entity/project/{name}.lean"])
    failure = check_run("control/lean/logs", "EntityRegistry", 1, b"fields.is_empty")
    assert failure["source"] == binding(registry) and "product" not in failure
    failure_log = files["control/lean/logs/EntityRegistry.log"]
    assert failure_log.count(b"error:") == 2 and b"'change' tactic failed" in failure_log
    assert b"unused termination hints" in failure_log and b"admit.resolve.resolve_entity" in failure_log

    roots = load("proof/axioms.json")
    assert set(roots) == {
        "EntityFieldSequence.exact", "EntityDeclaration.exactPlaces", "EntityDeclaration.exact",
        "EntityRegistry.skipResolved", "EntityRegistry.keepAbsentAfterRefusal", "EntityRegistry.recordOnlyAccepted",
        "EntityRegistry.exact", "EntityRegistry.fromEmpty", "ReadNameRegistry.exact", "ReadNameRegistry.membership",
        "ReadNameRegistry.freshMembership", "ReadNameRegistry.fromEmpty",
    }
    axioms = set().union(*map(set, roots.values()))
    assert not axioms.intersection({"sorryAx", "admit.resolve.resolve_entity", "admit.resolve.declarations_loop3",
                                    "admit.resolve.declarations_loop4"})
    check_run("proof/logs", "registry-fresh-replay", 0, b"Fresh default kernel accepted 12 roots")
    check_run("proof/logs", "registry-invalid-proof", 1, b"declaration type mismatch, 'EntityRegistry.exact'")
    check_run("entity/logs", "entity-fresh-replay", 0, b"Fresh default kernel accepted 3 roots")
    replayed = {line.removeprefix("Declared axiom in closure ") for line in
                files["proof/logs/registry-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms

    prefix = "subject/native/"
    corpus = files[prefix + "entity-fields-corpus.json"]
    frozen = files[prefix + "receipts/entity-fields-candidate.jsonl"]
    reference = load(prefix + "entity-fields-candidate.json")
    assert reference["source"] == subject and reference["input"] == binding(corpus)
    assert reference["output"] == binding(frozen)
    modified = files["control/native/receipts/duplicate-control.jsonl"]
    report = load("control/native/native-result.json")
    assert report["subject"] == control and report["candidate"] == subject
    assert report["input"] == reference["input"] and report["reference"] == reference["output"]
    assert report["run"]["exit"] == report["build"]["exit"] == report["link"]["exit"] == 0
    assert report["run"]["log"] == binding(modified)
    assert report["build"]["log"] == binding(files["control/native/receipts/locked-release-build.log"])
    original_rows = {row["path"]: row for row in map(json.loads, frozen.splitlines())}
    mutant_rows = {row["path"]: row for row in map(json.loads, modified.splitlines())}
    assert original_rows.keys() == mutant_rows.keys()
    assert len(original_rows) == report["cases"] == 38 and report["unchanged"] == 36
    differences = {key for key, row in original_rows.items() if row != mutant_rows[key]}
    assert differences == {"0.6/duplicate-entity-fields-skipped", "0.8/duplicate-entity-fields-skipped"}
    assert report["changed"].keys() == {f"{key}/{route}" for key in differences
                                       for route in ("text_admission", "wire_admission")}
    for label, recorded in report["changed"].items():
        path, route = label.rsplit("/", 1)
        errors = json.loads(mutant_rows[path][route]["report"])["errors"]
        assert errors == recorded and [entry["code"] for entry in errors] == ["RESERVED_NAME", "DUPLICATE_NAME"]
        assert errors[1:] == json.loads(original_rows[path][route]["report"])["errors"]
        assert errors[0]["loc"] == {"file": "entity-declaration.beh", "line": 36}

    identities = load("native/entity-identity-result.json")
    assert identities["subject"] == subject and identities["observations"] == reference["output"]
    assert identities["input"] == reference["input"]
    cases = identities["independent_cases"]
    assert len(cases) == 11 and sum(map(len, cases.values())) == 22
    assert set(cases) == {case for case, errors in load(prefix + "entity-fields-expected.json").items() if not errors}
    for path, fields in cases.items():
        for key, value in fields.items():
            body = bytes.fromhex(value["preimage"])
            assert body.startswith(b"behavior.entity.v1\0")
            assert value["digest"] == "sha256:" + hashlib.sha256(body).hexdigest()
            for route in ("text_admission", "wire_admission"):
                native = json.loads(original_rows[path][route]["report"])
                assert native["items"][key] == value["digest"]
    controls = identities["ref_as_identity_controls"]
    assert len(controls) == 4 and len({row["case"] for row in controls}) == 4
    for control_row in controls:
        assert cases[control_row["case"]]["entity:Asset"]["digest"] != control_row["wrong_digest"]
    print("Verified 12 fresh roots, the performed Rust control and 22 independently checked identities.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
