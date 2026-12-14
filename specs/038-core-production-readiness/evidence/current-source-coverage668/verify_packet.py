"""Verify the frozen coverage delta, macro dispatch and compiled source ownership."""

import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import posixpath
import re
import tarfile

ROOT = Path(__file__).resolve().parent
FORMAT = "core038.formatted-coverage668.v1"
TREE = "f991097c41674442399c5141b2b660d536ddb47b"
COMMIT = "99f2e724b1f12222a1bbc53a0d779a8625e4dcf5"
RESEARCH = "1cbacab026b165c9e4da79dc02376c152d37ae5d"
SPEC = "specs/038-core-production-readiness/inputs/"
PATCHED = {SPEC + "coverage_inventory.py", SPEC + "source-inventory/src/main.rs"}
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def read_archive():
    index = json.loads((ROOT / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for position, row in enumerate(index["parts"], 1):
        assert row["name"] == f"stage668.tar.xz.part{position:02d}"
        piece = (ROOT / row["name"]).read_bytes()
        assert 0 < len(piece) <= 90000 and binding(piece) == row["binding"]
        pieces.append(piece)
    archive = b"".join(pieces)
    assert binding(archive) == index["archive"] and len(archive) < 3 * 1024**2
    files = {}
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:xz") as tar:
        for member in tar:
            path = PurePosixPath(member.name)
            assert not path.is_absolute() and ".." not in path.parts and not DENIED.intersection(path.parts)
            assert member.isfile() and member.name not in files and member.size <= 16 * 1024**2
            data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
            files[member.name] = data
    assert files.keys() == index["files"].keys()
    return files


def verify_inventory(files):
    load = lambda name: json.loads(files[name])
    before = load("coverage/inputs-before.json")
    outcome = load("coverage/coverage-result.json")
    subject = load("release/subject.json")
    assert before["subject"] == outcome["subject"] == subject
    assert subject["tree"] == TREE and subject["commit"] == COMMIT
    assert load("previous/remote-readback.json")["commit"] == RESEARCH
    branch = load("release-vs-research.json")
    assert branch["research"] == RESEARCH and branch["candidate"] == COMMIT
    assert len(branch["changed_objects"]) == 36
    prior_bytes = files["coverage/previous-coverage.json.gz"]
    assert before["prior_inventory"] == outcome["prior_inventory"] == blob(prior_bytes)
    prior = json.loads(gzip.decompress(prior_bytes))
    current_bytes = files["coverage/coverage-current.json.gz"]
    assert outcome["inventory_archive"] == binding(current_bytes)
    current_raw = gzip.decompress(current_bytes)
    assert outcome["inventory_raw"] == binding(current_raw)
    actual = json.loads(current_raw)
    for name in ("families", "numeric_contract", "accepted_module_formats", "module_decoder_table",
                 "contract_precedence", "planned_roots", "observations"):
        assert actual[name] == prior[name]
    assert actual["generator"]["source_inventory_binary_sha256"] == outcome["collector_binary"]["sha256"]
    assert actual["summary"] == outcome["new_summary"] and prior["summary"] == outcome["old_summary"]
    assert actual["summary"]["families"] == 15 and actual["summary"]["schemas"] == 19
    assert actual["summary"]["rust_source_files"] == 71 and len(actual["catalogs"]) == 71
    for name, old in before["files"].items():
        target = files["source/" + name]
        original = files["previous/" + name] if name in PATCHED else target
        assert binding(original) == {key: old[key] for key in ("bytes", "sha256")}
        if name in PATCHED:
            assert original != target
    for row in actual["source_files"] + actual["schemas"] + actual["linked_sources"] + actual["generator"]["inputs"]:
        assert binding(files["source/" + row["path"]]) == {key: row[key] for key in ("bytes", "sha256")}
    old_files = {row["path"]: row for row in prior["source_files"]}
    changed = [row["path"] for row in actual["source_files"] if row != old_files[row["path"]]]
    drift = load("previous/inventory-drift.json")
    assert changed == outcome["changed_sources"] == [row["frozen"]["path"] for row in drift["changed_files"]]
    assert len(changed) == 25
    assert any(path.endswith("/invocation.rs") for path in changed)
    assert any(path.endswith("/invocation/replay.rs") for path in changed)
    for row in branch["changed_objects"]:
        if row["path"] in old_files:
            assert row["candidate_object"] == "100644 blob " + blob(files["source/" + row["path"]])
    wire_path = "crates/behavior-core/src/wire.rs"
    wire = files["source/" + wire_path].decode()
    [block] = re.findall(r"^module_decoders!\s*\{([^{}]*)\}", wire, re.M | re.S)
    symbols = re.findall(r"\((\w+)\s*,\s*(\w+)\)", block)
    actual_source_rows = [{"tuple": [{"path": version}, {"path": "ModuleDecoderProfile :: " + profile}]}
                          for version, profile in symbols]
    [wire_catalog] = [row for row in actual["catalogs"] if row["path"] == wire_path]
    invocation = wire_catalog["module_decoder_invocation"]
    assert invocation["rows"] == actual_source_rows == actual["module_decoder_table"]
    assert invocation["location"] == outcome["dispatch_location"]
    assert invocation["location"]["line"] == wire[:wire.index("module_decoders! {")].count("\n") + 1
    assert actual["accepted_module_formats"] == [
        re.search(rf'\bconst {version}: &str = "(\d+\.\d+)";', wire)[1]
        for version, _ in symbols] == ["0.4", "0.5", "0.6", "0.7", "0.8"]
    assert outcome["controls"]["accepted-original"] and outcome["controls"]["accepted-comment"]
    controls = {key: row["rejected"] for key, row in outcome["controls"].items() if isinstance(row, dict)}
    assert controls == {"wrong-explicit-profile": "ModuleDecoderOrderOrProfileChanged",
        "missing-version": "ModuleDecoderOrderOrProfileChanged", "wrong-order": "ModuleDecoderOrderOrProfileChanged",
        "changed-version-value": "ModuleVersionScopeChanged", "extra-profile": "ModuleDecoderProfileScopeChanged",
        "ambiguous-declaration": "MissingOrAmbiguousModuleDecoders"}
    for label in ("decoder_macro_retains_order_symbols_and_source_location",
                  "decoder_macro_refuses_ambiguous_or_malformed_rows"):
        assert (f"test tests::{label} ... ok").encode() in files["coverage/build-inventory.log"]
    assert b"test result: ok. 5 passed; 0 failed;" in files["coverage/build-inventory.log"]
    return subject, current_bytes, {row["path"] for row in actual["source_files"]}


def verify_compiled(files, subject, inventory, sources):
    load = lambda name: json.loads(files[name])
    results = load("coverage/coverage-compiled-release.json")
    assert results["subject"] == subject and results["inventory"] == binding(inventory)
    release_log = files["release/receipts/locked-release-build.log"]
    release = load("release/resident/libraries.json")["candidate"]
    assert release["tree"] == TREE and release["commit"] == COMMIT
    assert release["result"]["exit"] == 0 and release["result"]["log"] == results["locked_release_log"] == binding(release_log)
    lines = [json.loads(line) for line in release_log.splitlines() if line.startswith(b"{")]
    collected = set()
    for name, row in results["crate_dep_info"].items():
        [artifact] = [entry for entry in lines if entry["reason"] == "compiler-artifact" and entry["target"]["name"] == name]
        [metadata] = [path for path in artifact["filenames"] if path.endswith(".rmeta")]
        assert row["dep_info"] == PurePosixPath(metadata).stem.removeprefix("lib") + ".d"
        assert artifact["features"] == row["features"] == [] and artifact["profile"]["test"] is False
        assert artifact["profile"]["opt_level"] == "3" and artifact["profile"]["debug_assertions"] is False
        dep_info = files["coverage/release-dep-info/" + row["dep_info"]]
        assert row["dep_info_binding"] == binding(dep_info)
        paths = dep_info.decode().splitlines()[0].split(": ", 1)[1].split()
        compiled = [posixpath.normpath(path) for path in paths if path.endswith(".rs")]
        assert compiled == row["files"] and not collected.intersection(compiled)
        embedded = [posixpath.normpath(path) for path in paths if not path.endswith(".rs")]
        assert set(embedded) == set(row["embedded_json"])
        for path in embedded:
            assert binding(files["embedded/" + path]) == row["embedded_json"][path]
        collected.update(compiled)
    assert set(results["crate_dep_info"]) == {"behavior_core", "behavior_store", "behavior_verify"}
    assert len(collected) == results["observed_compiled_sources"] == 70
    assert sorted(sources - collected) == results["inventory_only"] == ["crates/behavior-core/src/eval/work.rs"]
    assert b'#[cfg(feature = "validation-work")]\n#[doc(hidden)]\npub mod work;' in files["source/crates/behavior-core/src/eval.rs"]


if __name__ == "__main__":
    files = read_archive()
    subject, inventory, sources = verify_inventory(files)
    verify_compiled(files, subject, inventory, sources)
    print("Verified 71 inventoried Rust files, all 70 compiled source paths and six rejected dispatch controls.")
