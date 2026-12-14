"""Verify read profile selection, exact archived replay and fresh-process delivery."""

import hashlib
import io
import json
import re
from pathlib import Path, PurePosixPath
import tarfile

ROOT = Path(__file__).resolve().parent
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}



def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def blob(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def read_archive():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == "core038.read-authority696.v1"
    parts = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage696.tar.xz.part{position:02d}"
        piece = (ROOT / row["name"]).read_bytes()
        assert 0 < len(piece) <= 90000 and binding(piece) == row["binding"]
        parts.append(piece)
    archive = b"".join(parts)
    assert binding(archive) == index["archive"] and len(archive) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as tar:
        for member in tar:
            path = PurePosixPath(member.name)
            assert not path.is_absolute() and ".." not in path.parts and not DENIED.intersection(path.parts)
            assert member.isfile() and member.name not in files and member.size <= 24 * 1024**2
            data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
            files[member.name] = data
    assert files.keys() == index["files"].keys()
    return files



END = "6913f619654afcaf8783ce6852f19f547fb37020"
PACKAGE = "DirectReadDispatch696"


def check_candidate(files, load):
    release = load("release/subject.json")
    patch = files["review/release-candidate.patch"]
    assert patch == (ROOT / "release-candidate.patch").read_bytes()
    delta = load("review/candidate-delta.json")
    assert release == delta["candidate"] and release["tree"] == delta["reconstructed_tree"] == END
    assert release["commit"] == "ffd7a12c0109676da6ffe57bc94e182c9dc98901"
    assert delta["baseline"]["tree"] == "f991097c41674442399c5141b2b660d536ddb47b"
    assert delta["tracked_paths"] == release["base_files_verified"] == 1683
    assert delta["patch"] == binding(patch)
    changed = {path.decode() for path in re.findall(rb"^\+\+\+ b/(.+)$", patch, re.M)}
    assert changed == set(delta["changed"]) == {
        "crates/behavior-core/src/eval.rs", "crates/behavior-core/src/read.rs", "crates/behavior-core/src/record.rs",
        "crates/behavior-store/src/store.rs", "schema/decision-record-0.8.schema.json", "schema/read-record-v2.schema.json",
    }
    assert load("release/schema-result.json")["subject"] == release
    bridge = load("review/profile-rebinding.json")
    assert bridge["release"] == release and bridge["extraction_subject"]["tree"] == release["baseline_tree"]
    assert bridge["changed"] == ["schema/decision-record-0.8.schema.json", "schema/read-record-v2.schema.json"]
    for file in ("read.rs", "record.rs"):
        key = "crates/behavior-core/src/" + file
        assert bridge["unchanged_owners"][key]["binding"] == binding(files["release/source/" + file])
        assert delta["changed"][key]["updated_blob"] == blob(files["release/source/" + file])
    return release


def check_extraction(files, load, release):
    scope = load("capture/scope-with-format.json")
    result = load("capture/result-with-format.json")
    compiler = load("capture/ReadDispatch696-receipt.json")
    emitter = load(f"capture/{PACKAGE}-receipt.json")
    raw_ir = files[f"capture/{PACKAGE}.llbc"]
    assert scope["trial"] == result["trial"] == release
    assert compiler["exit"] == emitter["exit"] == result["exit"] == 0
    assert compiler["input_tree"] == END and result["ir"] == compiler["intermediate"] == binding(raw_ir)
    translated = json.loads(raw_ir)
    assert not translated["has_errors"]
    options = translated["translated"]["options"]
    assert options["start_from"] == scope["start_from"]
    assert options["opaque"] == scope["opaque"] == ["crate::serialize::to_wire_json"]
    assert not any(options[name] for name in ("no_typecheck", "no_normalize", "skip_borrowck"))
    for name in ("read.rs", "record.rs", "semantic/module.rs"):
        path = "crates/behavior-core/src/" + name
        raw = files["release/source/" + name]
        assert scope["exact_sources"][path] == {"blob": blob(raw), "binding": binding(raw)}
        [entry] = [row for row in translated["translated"]["files"] if row and row["crate_name"] == "behavior_core"
                   and row["name"].get("Local") == path]
        assert entry["contents"].encode() == raw
    raw = files["capture/generated/Funs.lean"]
    assert result["products"]["Funs.lean"] == binding(raw)
    before = b"      record.RECORD_VERSION_CURRENT\n"
    after = b"      _root_.behavior_core.record.RECORD_VERSION_CURRENT\n"
    assert raw.count(before) == 1
    qualified = files["proof/project/QualifiedFuns.lean"]
    assert raw.replace(before, after) == qualified
    proof = load(f"proof/logs/{PACKAGE}-Funs.json")
    assert proof["exit"] == 0 and proof["source"] == binding(qualified)
    failed = load("action-attempt/result-with-format.json")
    assert failed["trial"] == release and failed["exit"] == 2
    assert load("action-attempt/DirectReadActionDispatch696-receipt.json")["exit"] == 2
    failure = files["action-attempt/DirectReadActionDispatch696.stdout"]
    assert b"Unimplemented" in failure and b"FnOnce" in failure


def check_proofs(files, load):
    previous = files["earlier/ProfileSelection.lean"]
    current = files["proof/project/ProfileSelection.lean"]
    assert current == previous.replace(b"DirectReadActionProfiles696", b"DirectReadDispatch696")
    assert load("proof/logs/profile-selection-rebound.json")["source"] == binding(current)
    root = files["proof/project/ReadReplayBinding.lean"]
    assert load("proof/logs/read-binding-3.json")["source"] == binding(root)
    checks = files["proof/project/ReadReplayBindingChecks.lean"].decode()
    names = {
        "ProfileSelection.exactRead", "ProfileSelection.absentReadUsesOriginalRule",
        "ProfileSelection.unknownReadDoesNotSelectRule", "ProfileSelection.exactDecision",
        "ReadReplayBinding.exactModuleCheck", "ReadReplayBinding.acceptsExactlyBoundModule",
        "ReadReplayBinding.sameHashAndProfileDoesNotAuthorizeDifferentWire",
        "ReadReplayBinding.hashMismatchIsReportedFirst", "ReadReplayBinding.historicalKindBindsSource",
        "ReadReplayBinding.currentKindBindsSource", "ReadReplayBinding.malformedHistoricalMarkerProducesNoToken",
    }
    recorded = load("proof/read-binding-proof-axioms.json")
    closure = set(load("proof/read-binding-kernel-axioms.json")["closure"])
    assert names == set(re.findall(r"^#check (\S+)$", checks, re.M)) == set(recorded)
    allowed = {"Classical.choice", "Quot.sound", "propext", "Aeneas.Std.core.option.Option.ok_or_else"}
    for kind in ("TypesExternal", "FunsExternal"):
        template = files[f"capture/generated/{kind}_Template.lean"].decode()
        allowed |= set(re.findall(r"^axiom\s+([\w.]+)", template, re.M))
    forbidden = {"sorryAx", "behavior_core.read.uses_nested_bindings", "behavior_core.record.has_complete_decision_profile",
                 "behavior_core.read.ReadReplayProfile.from_record", "behavior_core.read.ReadReplayProfile.check_module"}
    assert set().union(*(set(row) for row in recorded.values())) <= closure <= allowed
    assert not (forbidden & closure)
    for check, code, marker in (
        ("read-binding-fresh-kernel", 0, "Fresh default kernel accepted 11 roots"),
        ("read-binding-wrong-proof", 1, "declaration type mismatch, 'ReadReplayBinding.exactModuleCheck'"),
        ("read-binding-wire-control", 1, "ModuleRepresentationMismatch"),
    ):
        base = f"proof/logs/{check}"
        log = files[base + ".log"]
        receipt = load(base + ".json")
        assert receipt["exit"] == code and receipt["log"] == binding(log) and marker.encode() in log
    source = (b'  else if token.module_representation \xe2\x89\xa0 lib.wire source then\n'
              b'    .Err (.ModuleRepresentationMismatch (toStr "read replay profile"))\n  else .Ok ()')
    assert root.count(source) == 1
    assert files["proof/project/AcceptDifferentWire.lean"] == root.replace(source, b"  else .Ok ()")


def check_native(files, load, previous):
    observed = load("native/result.json")
    assert observed["subject"]["tree"] == "c4828dca39713a5ce65f573f5832423081427c8b"
    assert observed["link"]["exit"] == 0 and observed["fixtures"] == previous["native/fixtures.json"]
    for kind, expected_markers in (("baseline", 0), ("corrected", 4)):
        receipt = observed["results"][kind]
        assert receipt["records"] == previous[f"native/{kind}.jsonl"]
        raw = files[f"native/{kind}.jsonl"]
        assert receipt["run"]["exit"] == 0 and receipt["run"]["log"] == binding(raw)
        rows = [json.loads(row) for row in raw.splitlines()]
        assert len(rows) == receipt["cases"] == 6 and sum(row["marked"] for row in rows) == expected_markers
        assert all(row["original_bindings"] == 1 and row["same_hash_and_profile"] for row in rows)
        assert all("different module representation" in row["different_wire"] for row in rows)
        assert all(row["different_subject"].endswith("different module") for row in rows)


if __name__ == "__main__":
    files = read_archive()
    load = lambda path: json.loads(files[path])
    assert load("previous/remote-readback.json")["commit"] == "2d5eb8bd76bb06c3c22633c1ee04e858a0abd1f3"
    previous = load("previous/archive-index.json")["files"]
    release = check_candidate(files, load)
    check_extraction(files, load, release)
    check_proofs(files, load)
    check_native(files, load, previous)
    print("Verified the exact release patch, 11 kernel-checked roots and 12 native module-binding controls.")
