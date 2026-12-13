"""Verify the behavior declaration proofs, the performed control, and native observations."""

import hashlib
import io
import json
from pathlib import Path
import tarfile

FORMAT = "core038.behavior-declarations630.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage630.tar.xz.part{slot:02d}"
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
    assert previous["commit"] == "79f4bddb7eb4637c3b4e83eba9c0d8c4bf350915" and previous["byte_equal_files"] == 7
    parent_index = load("previous/publication/archive-index.json")
    for path in ("subject.json", "scope.json", "result.json", "source/crates/behavior-core/src/admit/resolve.rs"):
        assert binding(files["subject/" + path]) == parent_index["files"]["subject/" + path]
    subject = load("subject/subject.json")
    control = load("control/subject.json")
    assert subject["tree"] == "b5aad2564a6825696806a0593fcfb8cc2a488465"
    assert control["tree"] == "1924eb2d136a355bf0bcd91b59d63ab4c547751e"
    assert control["base"] == subject["commit"] and control["base_tree"] == subject["tree"]
    current = files["subject/source/" + subject["source"]["path"]]
    variant = files["control/source/" + control["source"]["path"]]
    original = b"            && a.command_effects.is_empty()\n"
    assert current.count(original) == 1 and variant == current.replace(original, b"")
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
    section = patched[patched.index(b"def admit.resolve.declarations_loop10.body\n"):
                      patched.index(b"def admit.resolve.declarations_loop10\n")]
    assert b"EFFECTLESS_ACTION" in section and b"command_effects" not in section

    proof = files["proof/project/BehaviorDeclarations.lean"]
    assert proof == files["control/lean/project/BehaviorDeclarations.lean"]
    failure = check_run("control/lean/logs", "BehaviorDeclarations", 1, b"EFFECTLESS_ACTION")
    failure_log = files["control/lean/logs/BehaviorDeclarations.log"]
    assert failure["source"] == binding(proof) and "product" not in failure and b"command_effects" in failure_log
    for name in ("BehaviorNames", "BehaviorScan", "BehaviorActionSite", "BehaviorDeclarations",
                 "JoinedDeclarationPasses", "BehaviorDeclarationChecks"):
        assert check_run("proof/logs", name, 0)["source"] == binding(files[f"proof/project/{name}.lean"])
    roots = load("proof/axioms.json")
    assert set(roots) == {
        "BehaviorNames.exactClaim", "BehaviorScan.exact", "BehaviorActionSite.exactProfile",
        "BehaviorActionSite.exactScan", "BehaviorActionSite.exact", "BehaviorDeclarations.exactEntityCheck",
        "BehaviorDeclarations.exactDerived", "BehaviorDeclarations.exactInvariant", "BehaviorDeclarations.exactGlobal",
        "BehaviorDeclarations.exactConstraint", "BehaviorDeclarations.exactActions",
        "JoinedDeclarationPasses.exactPasses", "JoinedDeclarationPasses.exact", "JoinedDeclarationPasses.throughAdmission",
    }
    axioms = set().union(*map(set, roots.values()))
    assert "sorryAx" not in axioms and not any(name.startswith("admit.resolve.declarations_loop") for name in axioms)
    check_run("proof/logs", "declared-behaviors-fresh-replay", 0, b"Fresh default kernel accepted 14 roots")
    check_run("proof/logs", "declared-behaviors-invalid-proof", 1,
              b"declaration type mismatch, 'JoinedDeclarationPasses.exact'")
    replayed = {line.removeprefix("Declared axiom in closure ") for line in
                files["proof/logs/declared-behaviors-fresh-replay.log"].decode().splitlines()
                if line.startswith("Declared axiom in closure ")}
    assert replayed == axioms

    def by_path(lines):
        rows = [json.loads(line) for line in lines.splitlines()]
        indexed = {row["path"]: row for row in rows}
        assert len(rows) == len(indexed)
        return indexed

    expected = load("native/behavior-expected.json")
    raw = files["native/behavior-observed.jsonl"]
    observed = by_path(raw)
    result = load("native/behavior-result.json")
    assert result["subject"] == subject
    assert result["input"] == binding(files["native/behavior-corpus.json"]) and result["output"] == binding(raw)
    assert set(expected) == set(observed) == {row["path"] for row in load("native/behavior-corpus.json")}
    assert result["cases"] == len(expected) == 36
    assert sum(bool(errors) for errors in expected.values()) == result["refusals"] == 29
    routes = ("text_admission", "wire_admission")
    for path, want in expected.items():
        row = observed[path]
        assert row["text_admission"] == row["wire_admission"]
        for route in routes:
            report = json.loads(row[route]["report"])
            assert report["errors"] == want and report["ok"] == (not want)
            assert report["ok"] == (row[route]["module_debug"] is not None)
    assert expected["0.6/effectless"][0]["code"] == "ARITY_MISMATCH"
    assert expected["0.8/effectless-before-parameters"][0]["code"] == "EFFECTLESS_ACTION"
    assert expected["0.6/derived-then-action"] == expected["0.8/derived-then-action"][:1]
    assert len(expected["0.8/derived-then-action"]) == 2

    variant_raw = files["control/native/receipts/command-effect-control.jsonl"]
    mutant = by_path(variant_raw)
    native_control = load("control/native/native-result.json")
    assert native_control["subject"] == control and native_control["candidate"] == subject
    assert native_control["input"] == result["input"] and native_control["reference"] == result["output"]
    assert native_control["build"]["log"] == binding(files["control/native/receipts/locked-release-build.log"])
    assert all(native_control[key]["exit"] == 0 for key in ("build", "link", "run"))
    assert native_control["run"]["log"] == binding(variant_raw) and set(mutant) == set(observed)
    changes = {path for path, row in observed.items() if row != mutant[path]}
    assert changes == {"0.8/command-only", "0.8/command-effect-reaches-parameters"} and native_control["unchanged"] == 34
    assert set(native_control["changed"]) == {f"{path}/{route}" for path in changes for route in routes}
    for path in changes:
        for route in routes:
            initial = json.loads(observed[path][route]["report"])
            actual = json.loads(mutant[path][route]["report"])
            assert initial["errors"] == expected[path] and not actual["ok"]
            assert actual["errors"] == [{"code": "EFFECTLESS_ACTION", "loc": {"file": "behavior-declarations.beh", "line": 30},
                                         "message": "an action must declare a state or command effect"}]
    print("Verified 14 fresh roots, 36 public cases and the performed command effect control.")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
