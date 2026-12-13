"""Verify the command declaration proofs, the performed control, and native identities."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.command-declarations629.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage629.tar.xz.part{slot:02d}"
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
    assert previous["commit"] == "cbb0f1ab7e30c3a9e27b8cc6fd64ea77d5a045bc" and previous["byte_equal_files"] == 7
    parent_index = load("previous/publication/archive-index.json")
    for path in ("subject.json", "scope.json", "result.json", "source/crates/behavior-core/src/admit/resolve.rs"):
        assert binding(files["subject/" + path]) == parent_index["files"]["subject/" + path]
    subject = load("subject/subject.json")
    control = load("control/subject.json")
    assert subject["tree"] == "b5aad2564a6825696806a0593fcfb8cc2a488465"
    assert control["tree"] == "2f7b574a26f242ced06ef28de36510ac125d3400"
    assert control["base"] == subject["commit"] and control["base_tree"] == subject["tree"]
    current = files["subject/source/" + subject["source"]["path"]]
    variant = files["control/source/" + control["source"]["path"]]
    original = b"if is_ref_type(&field.ty) {"
    assert current.count(original) == 1
    assert variant == current.replace(
        original, b"if is_ref_type(&field.ty) && !matches!(field.ty, crate::wire::WType::Option(_)) {",
    )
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
    section = patched[patched.index(b"def admit.resolve.declarations_loop5_loop0.body\n"):
                      patched.index(b"def admit.resolve.declarations_loop5_loop0\n")]
    assert b"is_ref_type" in section and b".Option" in section

    proof = files["proof/project/CommandFieldAdmission.lean"]
    assert proof == files["control/lean/project/CommandFieldAdmission.lean"]
    failure = check_run("control/lean/logs", "CommandFieldAdmission", 1, b"'change' tactic failed")
    assert failure["source"] == binding(proof) and "product" not in failure
    failure_log = files["control/lean/logs/CommandFieldAdmission.log"]
    assert failure_log.count(b"error:") == 1 and b".Option =>" in failure_log
    for name in ("CommandFieldAdmission", "CommandDeclarations", "CommandDeclarationChecks"):
        assert check_run("proof/logs", name, 0)["source"] == binding(files[f"proof/project/{name}.lean"])
    roots = load("proof/axioms.json")
    assert set(roots) == {
        "CommandFieldAdmission.exactAllowed", "CommandFieldAdmission.bounds",
        "CommandFieldAdmission.exactLoop", "CommandFieldAdmission.fromEmpty",
        "CommandDeclarations.exactCompare", "CommandDeclarations.exactFinish",
        "CommandDeclarations.rejectedBeforeIdentity", "CommandDeclarations.exact",
    }
    axioms = set().union(*map(set, roots.values()))
    assert all(not name.startswith("admit.resolve.declarations_loop5") and name != "sorryAx" for name in axioms)
    check_run("proof/logs", "declared-commands-fresh-replay", 0, b"Fresh default kernel accepted 8 roots")
    check_run("proof/logs", "declared-commands-invalid-proof", 1,
              b"declaration type mismatch, 'CommandDeclarations.exact'")
    replayed = {line.removeprefix("Declared axiom in closure ") for line in
                files["proof/logs/declared-commands-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms

    def by_path(lines):
        rows = [json.loads(line) for line in lines.splitlines()]
        indexed = {row["path"]: row for row in rows}
        assert len(rows) == len(indexed)
        return indexed

    expected = load("native/commands-expected.json")
    raw = files["native/commands-observed.jsonl"]
    observed = by_path(raw)
    result = load("native/commands-result.json")
    assert result["subject"] == subject
    assert result["input"] == binding(files["native/commands-corpus.json"]) and result["output"] == binding(raw)
    assert set(expected) == set(observed) == {row["path"] for row in load("native/commands-corpus.json")}
    assert result["cases"] == len(expected) == 25 and result["refusals"] == 14 and result["identities"] == 11
    assert sum(bool(row["errors"]) for row in expected.values()) == 14
    routes = ("text_admission", "wire_admission")
    for path, want in expected.items():
        row = observed[path]
        if "decode" in want:
            text = json.loads(row["text_admission"]["report"])
            assert not text["ok"] and text["errors"] == want["decode"]["text"]
            assert row["wire_admission"] == {"decode_error": want["decode"]["wire"]}
            continue
        for route in routes:
            report = json.loads(row[route]["report"])
            assert report["errors"] == want["errors"] and report["ok"] == (not want["errors"])
            if want["identity"] is not None:
                preimage = bytes.fromhex(want["preimage"])
                assert preimage.startswith(b"behavior.command_declaration.v1\0")
                assert want["identity"] == "sha256:" + hashlib.sha256(preimage).hexdigest()
                assert report["items"]["command:Receipt"] == want["identity"]
    stable = {expected[key]["identity"] for key in (*[f"permutation-{i}" for i in range(6)], "relocated")}
    assert len(stable) == 1 and expected["changed-type"]["identity"] not in stable

    direct_raw = files["native/direct-wire-observed.jsonl"]
    direct = by_path(direct_raw)
    direct_receipt = load("native/direct-wire-result.json")
    assert direct_receipt["subject"] == subject and direct_receipt["case_count"] == len(direct) == 3
    assert direct_receipt["build_input"] == binding(files["native/direct_wire.rs"])
    assert direct_receipt["input"] == binding(files["native/direct-wire-corpus.json"])
    assert direct_receipt["output"] == binding(direct_raw)
    assert set(direct) == {path for path, want in expected.items() if "decode" in want}
    for path, row in direct.items():
        report = json.loads(row["admit_wire"]["report"])
        assert not report["ok"] and row["admit_wire"]["module_debug"] is None
        assert report["errors"] == expected[path]["errors"]

    variant_raw = files["control/native/receipts/optional-ref-control.jsonl"]
    mutant = by_path(variant_raw)
    native_control = load("control/native/native-result.json")
    assert native_control["subject"] == control and native_control["candidate"] == subject
    assert native_control["input"] == result["input"] and native_control["reference"] == result["output"]
    assert native_control["build"]["log"] == binding(files["control/native/receipts/locked-release-build.log"])
    assert all(native_control[key]["exit"] == 0 for key in ("build", "link", "run"))
    assert native_control["run"]["log"] == binding(variant_raw) and set(mutant) == set(observed)
    changes = {path for path, row in observed.items() if row != mutant[path]}
    expected_codes = {
        "optional-reference-with-known-target": [],
        "optional-reference-rejected-before-target-resolution": ["UNKNOWN_ENTITY"],
        "nested-reference-check-precedes-nested-type-check": ["NESTED_OPTION"],
    }
    assert changes == expected_codes.keys() and native_control["unchanged"] == 22
    assert set(native_control["changed"]) == {f"{path}/{route}" for path in changes for route in routes}
    for path in changes:
        for route in routes:
            initial = json.loads(observed[path][route]["report"])
            actual = json.loads(mutant[path][route]["report"])
            assert [error["code"] for error in initial["errors"]] == ["TYPE_MISMATCH"]
            assert [error["code"] for error in actual["errors"]] == expected_codes[path]
            assert actual["ok"] == (not expected_codes[path])
    print("Verified 8 fresh roots, the performed optional-reference control, 25 public and 3 typed-wire cases, and 11 independent identities.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
