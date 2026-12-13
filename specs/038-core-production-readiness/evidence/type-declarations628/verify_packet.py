"""Verify the enum and nominal proofs, the performed control, and native identities."""

import hashlib
import io
import re
import json
from pathlib import Path
import tarfile

FORMAT = "core038.type-declarations628.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage628.tar.xz.part{slot:02d}"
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
    assert previous["commit"] == "6896542dcd6341d8865938b2aa438e3dbbc4b3ce" and previous["byte_equal_files"] == 7
    parent_index = load("previous/publication/archive-index.json")
    for path in ("subject.json", "scope.json", "result.json", "source/crates/behavior-core/src/admit/resolve.rs"):
        assert binding(files["subject/" + path]) == parent_index["files"]["subject/" + path]
    subject = load("subject/subject.json")
    control = load("control/subject.json")
    assert subject["tree"] == "b5aad2564a6825696806a0593fcfb8cc2a488465"
    assert control["tree"] == "9ab75cb3a9dd87cbef29bbfc3d16a26ab8edb24d"
    assert control["base"] == subject["commit"] and control["base_tree"] == subject["tree"]
    current = files["subject/source/" + subject["source"]["path"]]
    variant = files["control/source/" + control["source"]["path"]]
    original = b"if !enum_values_are_unique(&e.values) {"
    assert current.count(original) == 1
    assert variant == current.replace(original, b"if !enum_values_are_unique(&e.values) && e.values.len() <= 2 {")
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
    section = patched[patched.index(b"def admit.resolve.declarations_loop0.body\n"):
                      patched.index(b"def admit.resolve.declarations_loop0\n")]
    assert b"enum_values_are_unique" in section and b"2#usize" in section

    enum = files["proof/project/EnumDeclarations.lean"]
    assert enum == files["control/lean/project/EnumDeclarations.lean"]
    assert check_run("proof/logs", "EnumDeclarations", 0)["source"] == binding(enum)
    failure = check_run("control/lean/logs", "EnumDeclarations", 1, "length ≤ 2".encode())
    assert failure["source"] == binding(enum) and "product" not in failure
    failure_log = files["control/lean/logs/EnumDeclarations.log"]
    assert failure_log.count(b"error:") == 1 and b"Type mismatch" in failure_log
    assert b"refusedLater" in failure_log and b"Refusal.repeated" in failure_log

    roots = load("proof/axioms.json")
    assert set(roots) == {
        "DeclarationNameClaims.exactClaim", "DeclarationNameClaims.fromEmpty",
        "EnumValueUniqueness.distinctIff", "EnumValueUniqueness.exact", "TypeDeclarationPass.exactScan",
        "EnumDeclarations.exact", "NominalOperationProducts.exact", "NominalChecks.exactPrimitive",
        "NominalChecks.exactScale", "NominalDeclarations.exact",
    }
    axioms = set().union(*map(set, roots.values()))
    assert not axioms.intersection({"sorryAx", "admit.resolve.enum_values_are_unique",
                                    "admit.resolve.declarations_loop0", "admit.resolve.declarations_loop1"})
    for name in ("TypeDeclarationPass", "EnumValueUniqueness", "NominalOperationProducts", "NominalChecks", "NominalDeclarations"):
        assert check_run("proof/logs", name, 0)["source"] == binding(files[f"proof/project/{name}.lean"])
    check_run("proof/logs", "declared-types-fresh-replay", 0, b"Fresh default kernel accepted 10 roots")
    check_run("proof/logs", "declared-types-invalid-proof", 1,
              b"declaration type mismatch, 'NominalDeclarations.exact'")
    check_run("claims/logs", "claims-fresh-replay", 0, b"Fresh default kernel accepted 5 roots")
    replayed = {line.removeprefix("Declared axiom in closure ") for line in
                files["proof/logs/declared-types-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms

    routes = ("text_admission", "wire_admission")
    for group, item, count, refuses in (("enum", "enum:Mode", 24, 14), ("nominal-scale", "nominal:Measure", 22, 14)):
        prefix = f"native/{group}-"
        result = load(prefix + "result.json")
        raw = files[prefix + "observed.jsonl"]
        assert result["subject"] == subject and result["input"] == binding(files[prefix + "corpus.json"])
        assert result["output"] == binding(raw)
        expected = load(prefix + "expected.json")
        observations = {item["path"]: item for item in map(json.loads, raw.splitlines())}
        assert observations.keys() == expected.keys() and len(expected) == result["cases"] == count
        assert sum(bool(row["errors"]) for row in expected.values()) == result["refusals"] == refuses
        for path, verdict in expected.items():
            for route in routes:
                actual = json.loads(observations[path][route]["report"])
                assert actual["errors"] == verdict["errors"] and actual["ok"] == (not verdict["errors"])
                if actual["ok"]:
                    assert actual["items"][item] == verdict["identity"]
    original = {item["path"]: item for item in map(json.loads, files["native/enum-observed.jsonl"].splitlines())}
    changed_raw = files["control/native/receipts/enum-duplicate-control.jsonl"]
    mutant = {item["path"]: item for item in map(json.loads, changed_raw.splitlines())}
    result = load("control/native/native-result.json")
    assert result["subject"] == control and result["candidate"] == subject and result["run"]["exit"] == 0
    assert result["input"] == binding(files["native/enum-corpus.json"])
    assert result["reference"] == binding(files["native/enum-observed.jsonl"])
    assert result["build"]["log"] == binding(files["control/native/receipts/locked-release-build.log"])
    assert result["build"]["exit"] == result["link"]["exit"] == 0 and result["run"]["log"] == binding(changed_raw)
    assert original.keys() == mutant.keys() and result["cases"] == len(original) == 24
    changed = {path for path, row in original.items() if row != mutant[path]}
    assert result["unchanged"] == 18 and changed == {
        f"{profile}/{case}" for profile in ("0.6", "0.8")
        for case in ("adjacent-repeat", "separated-repeat", "unicode-repeat")
    }
    assert set(result["changed"]) == {f"{path}/{route}" for path in changed for route in routes}
    for path in changed:
        for route in routes:
            initial = json.loads(original[path][route]["report"])
            actual = json.loads(mutant[path][route]["report"])
            assert actual["ok"] and not actual["errors"]
            assert [error["code"] for error in initial["errors"]] == ["DUPLICATE_NAME"]

    native_prefix = "subject/native/"
    ident = load("native/nominal-identity-result.json")
    nominal_ref = load(native_prefix + "nominal-operations-candidate.json")
    assert ident["subject"] == nominal_ref["source"] == subject
    assert ident["input"] == nominal_ref["input"] == binding(files[native_prefix + "nominal-operations-corpus.json"])
    values = files[native_prefix + "receipts/nominal-operations-candidate.jsonl"]
    assert ident["observations"] == nominal_ref["output"] == binding(values)
    observed = {item["path"]: item for item in map(json.loads, values.splitlines())}
    assert len(ident["identities"]) == 112 and len(observed) == 126
    assert set(ident["identities"]) == {case for case, expected in
        load(native_prefix + "nominal-operations-expected.json").items() if not expected["errors"]}
    for case, record in ident["identities"].items():
        body = bytes.fromhex(record["preimage"])
        assert body.startswith((b"behavior.nominal.v1\0", b"behavior.nominal.fixed.v1\0"))
        assert record["identity"] == "sha256:" + hashlib.sha256(body).hexdigest()
        for route in routes:
            actual = json.loads(observed[case][route]["report"])
            assert actual["ok"] and actual["items"]["nominal:Measure"] == record["identity"]
    print("Verified 10 fresh roots, performed long-enum control, 46 directed cases and 112 independent nominal identities.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
