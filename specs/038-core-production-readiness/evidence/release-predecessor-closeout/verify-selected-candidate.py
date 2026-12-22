"""Verify the selected release artifacts and reproduce the current hold decision."""

import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
import re
from pathlib import Path
import runpy
import subprocess
import sys
import tarfile
import tempfile

SCOPE = Path(__file__).resolve().parents[2]
LIMIT = 65_000_000
PREVIEW_FULL_PACKET = "release-integration-preview-full-check"
ASSETS = {"SHA256SUMS", "behavior-0.16.0-x86_64-linux-musl",
          "behavior-conformance-0.16.0.tar.gz", "release-manifest.json"}
GATES = ("cargo fmt", "clippy", "cargo test", "prepared state work", "incremental validation work",
         "cargo build", "determinism check", "boundary", "public surface", "external consumer",
         "workflows", "terms", "script tests")
STEPS = ("1 gates", "2 reproducible", "3 version", "4 clean run", "5 conformance")


def require(ok, name):
    if not ok:
        raise ValueError(name)


def load(path):
    return json.loads(path.read_bytes())


def binding(path):
    content = path.read_bytes()
    return {"bytes": len(content), "sha256": sha256(content).hexdigest()}


def extract(path, expected, target):
    require(binding(path) == {key: expected[key] for key in ("bytes", "sha256")}, f"Archive differs: {path.name}")
    target.mkdir()
    with tarfile.open(path, "r:xz") as archive:
        members = archive.getmembers()
        names = {member.name for member in members}
        require(len(names) == len(members) and all(member.isfile() for member in members)
                and all(not Path(name).is_absolute() and ".." not in Path(name).parts for name in names),
                f"Archive inventory differs: {path.name}")
        archive.extractall(target, filter="data")


def required_status(directory, filename, status):
    require(int((directory / filename).read_text()) == status, f"Unexpected status for {filename}")


def check_distribution(dist, expected):
    names = {item.name for item in expected.iterdir()}
    require({item.name for item in dist.iterdir()} == names, "Unexpected external distribution inventory")
    for name in sorted(names):
        require(binding(dist / name) == binding(expected / name), f"External asset differs: {name}")


def check_package(directory, manifest, subject, dist):
    trace = (directory / "release.log").read_text().splitlines()
    original_gates = [line.removeprefix("gates: ") for line in trace if line.startswith("gates: ")]
    require(original_gates == [*GATES, "FAILED script tests"]
            and any("rg: command not found" in line for line in trace),
            "Original quality gate receipt differs")
    required_status(directory, "release.exit", 1)
    required_status(directory, "resume-script-tests.exit", 0)
    resumed = (directory / "resume-script-tests.log").read_text()
    require("test_digest_subset: OK" in resumed and "test_resulting_state_determinism: OK" in resumed
            and "FAILED" not in resumed, "Repeated script gate receipt differs")
    required_status(directory, "release-package.exit", 0)
    log = (directory / "release-package.log").read_text().splitlines()
    require(tuple(line.removeprefix("release-check: step ") for line in log
                  if line.startswith("release-check: step ")) == STEPS
            and any(line.startswith("release-check: OK (") for line in log), "Package steps differ")
    require(manifest["canonical_release_gates"] == len(GATES)
            and tuple(manifest["release_steps"]) == STEPS, "Published release receipt differs")
    require({item.name for item in (directory / "dist").iterdir()} == ASSETS
            and set(manifest["asset_hashes"]) == {"dist/" + name for name in ASSETS},
            "Unexpected distribution inventory")
    for path, digest in manifest["asset_hashes"].items():
        require(binding(directory / path)["sha256"] == digest, f"Packaged asset differs: {path}")
    if dist is not None:
        check_distribution(dist, directory / "dist")
    release = load(directory / "dist/release-manifest.json")
    require(release["commit"] == subject["commit"], "Packaged executable uses another source")
    return release


def check_rebuild(directory, manifest, package, subject):
    receipt = load(directory / "restore-receipt.json")
    require({key: receipt["source"][key] for key in subject} == subject
            and receipt["standalone_git_object_store"], "Restored build identity differs")
    require(receipt["candidate_archive"] == {key: package["archive"][key] for key in ("sha256", "bytes")},
            "Build used another published candidate")
    for filename in ("restore.exit", "rebuild.exit", "comparison.exit"):
        required_status(directory, filename, 0)
    result = load(directory / "comparison-result.json")
    require(result["source"] == subject and result["number_of_cases"] == result["equal_cases"] == 433
            and result["problems"] == 0 and manifest["matched_public_cli_cases"] == 433,
            "Independent frozen CLI comparison differs")
    require(len(result["rows"]) == 433 and sum("replay" in row["run"]["candidate"] for row in result["rows"]) == 122
            and sum("side_record" in row["run"]["candidate"] for row in result["rows"]) == 2,
            "Independent public replay and side-record coverage differs")
    require(manifest["reproduced_assets"] == package["asset_hashes"]
            and (directory / "asset-comparison.log").read_text().startswith("All four independently rebuilt assets match"),
            "Independent asset comparison differs")
    return result["equal_cases"]


def check_guest(directory, subject, verified):
    replay = subprocess.check_output([sys.executable, "-B", "recompute.py"], cwd=directory, timeout=60)
    guest = json.loads(replay)
    require(guest == load(directory / "results.json") and guest["source"] == subject
            and guest["endpoint"] == verified["endpoint"] and guest["diagnostic_guest_only"],
            "Guest evidence identity or scope differs")
    require(guest["products"] == 3721 and guest["original_observations"] == 682
            and guest["resident_restarts"] == 6 and guest["prefix_restarts"] == 16,
            "Frozen guest products or recovery coverage differs")
    require(guest["guest"]["passing"] == verified["controlled_guest_latency"]["backend-predecessor-guest"]["passing"],
            "Frozen guest verdict differs")
    return guest


def controls(root, verify, doc):
    checks = [
        ("other-source", "Selected source differs from the kit"),
        ("changed-limit", "Frozen latency threshold differs"),
        ("dropped-repeat", "Frozen trial order differs"),
        ("relabeled-guest", "Guest receipt must keep its diagnostic scope"),
    ]
    for name, message in checks:
        changed = deepcopy(doc)
        candidate = changed["selected_release_campaign"]
        if name == "other-source":
            candidate["subject"] = changed["previous_release_campaign"]["subject"]
        elif name == "changed-limit":
            changed["statistics"]["p95_limit_ns"] += 1
        elif name == "dropped-repeat":
            candidate["resident_trials"].pop()
        else:
            for receipt in candidate["observed_guest_environments"].values():
                receipt["diagnostic_guest_only"] = False
        try:
            verify(root, changed)
        except ValueError as error:
            require(str(error) == message, f"{name} control failed for another reason")
        else:
            raise ValueError(f"{name} evidence was accepted")
    return [name for name, _ in checks]


def open_packet(evidence, work, name, archive, receipt, subject_key, subject):
    source_dir = evidence / name
    report = load(source_dir / receipt)
    identity = report
    for key in subject_key:
        identity = identity[key]
    require(identity == subject, f"Evidence belongs to another source: {name}")
    target = work / name
    extract(source_dir / archive, report["archive"], target)
    if "files" in report:
        names = {path.relative_to(target).as_posix() for path in target.rglob("*") if path.is_file()}
        require(names == set(report["files"]), f"Unexpected evidence inventory: {name}")
        for path, pin in report["files"].items():
            require(binding(target / path) == pin, f"Evidence member differs: {name}/{path}")
    return target, report


def json_check(directory, script, *args):
    receipt = subprocess.check_output([sys.executable, "-B", script, *args], cwd=directory, timeout=120)
    return json.loads(receipt)


def test_counts(lines, start, stop):
    start_index = lines.index("gates: " + start)
    stop_index = lines.index("gates: " + stop)
    require(start_index < stop_index, f"Test gate order differs: {start}")
    regex = re.compile(r"^test result: ok\. (\d+) passed; 0 failed; (\d+) ignored;")
    counts = [list(map(int, found.groups())) for line in lines[start_index + 1:stop_index]
              if (found := regex.match(line))]
    require(bool(counts), f"Missing test results: {start}")
    return {"passed": sum(row[0] for row in counts), "ignored": sum(row[1] for row in counts)}


def check_full_release(evidence, work, subject, package, release_manifest):
    directory, receipt = open_packet(
        evidence, work, "release-selected-full-check", "full-release-check.tar.xz",
        "manifest.json", ("source",), subject,
    )
    required_status(directory, "release.exit", 0)
    require((directory / "source.txt").read_text().splitlines() ==
            [subject["commit"], subject["tree"], package["source"]["parent"]]
            and not (directory / "source-after.txt").read_bytes(),
            "End-to-end gate run source differs")
    log = (directory / "release.log").read_text().splitlines()
    gates = [line.removeprefix("gates: ") for line in log if line.startswith("gates: ")]
    steps = [line.removeprefix("release-check: step ") for line in log if line.startswith("release-check: step ")]
    final = [line for line in log if line.startswith("release-check: ")
             and not line.startswith("release-check: step ")]
    require(gates == [*GATES, "OK"] and steps == list(STEPS)
            and len(final) == 1 and final[0].startswith("release-check: OK ("),
            "End-to-end release gate sequence or result differs")
    counts = {
        "workspace": test_counts(log, "cargo test", "prepared state work"),
        "external_consumer": test_counts(log, "external consumer", "workflows"),
    }
    require(counts == receipt["test_counts"] == package["test_counts"],
            "End-to-end gate test results differ")
    require("slow_release_build: OK" in log
            and load(directory / "release-manifest.json") == release_manifest
            and binding(directory / "SHA256SUMS")["sha256"] == package["asset_hashes"]["dist/SHA256SUMS"],
            "End-to-end packaged release does not match the selected manifest")
    assets = load(directory / "asset-comparison.json")
    require(set(assets) == ASSETS
            and all(assets[name]["sha256"] == package["asset_hashes"]["dist/" + name] for name in assets)
            and receipt["verified_distribution_assets"] == assets,
            "End-to-end packaged assets differ")
    return {"canonical_gates": len(GATES), "release_steps": len(STEPS),
            "test_counts": counts, "exact_distribution_assets": len(assets)}


def check_supplemental(root, work, subject, endpoint, release_manifest, lean, inspect_images):
    evidence = root / "evidence"
    consumer, manifest = open_packet(
        evidence, work, "release-selected-consumer", "selected-consumer.tar.xz",
        "report.json", ("source",), subject,
    )
    consumer_result = json_check(consumer, "verify-selected-consumer.py")
    require(consumer_result == {key: value for key, value in manifest["results"].items() if key != "controls_refused"}
            and consumer_result["selected_core"] == subject
            and not consumer_result["independent_production_acceptance"],
            "Downstream review differs or was recorded as production acceptance")

    snapshots, manifest = open_packet(
        evidence, work, "release-selected-device-snapshots", "selected-device-snapshots.tar.xz",
        "report.json", ("source",), subject,
    )
    for profile in ("07", "08"):
        reference = load(snapshots / f"native-v{profile}/reference.json")
        require(reference["source"] == subject, f"Snapshot uses a different source: {profile}")
    snapshot_result = json_check(
        snapshots, "check_snapshots.py", str(root / "inputs/verify-device-recovery.py"),
    )
    require(manifest["interruption_scope"] == "guest snapshot reconstruction"
            and snapshot_result == manifest["checked"]
            and not snapshot_result["production_device_qualification"],
            "Snapshot recovery evidence differs or was recorded as device qualification")

    cuts, manifest = open_packet(
        evidence, work, "release-selected-journal-interruption", "journal-interruption.tar.xz",
        "manifest.json", ("source",), subject,
    )
    arguments = ["--inspect-images"] if inspect_images else []
    replay = json_check(cuts, "audit.py", ".", *arguments)
    require(manifest["precise_scope"] == "guest diagnostic"
            and replay == {**manifest["block_recovery"], "inspected_images": inspect_images}
            and replay["source"] == subject, "Guest ext4 interruption replay differs")
    pressure = json_check(cuts / "enospc", "audit.py")
    require(pressure == manifest["space_exhaustion"] and pressure["source"] == subject,
            "Guest storage-full evidence differs")

    lifecycle, lifecycle_manifest = open_packet(
        evidence, work, "release-selected-large-lifecycle", "selected-large-lifecycle.tar.xz",
        "manifest.json", ("source",), subject,
    )
    baseline = evidence / "release-large-lifecycle/large-lifecycle.tar.xz"
    lifecycle_result = json_check(lifecycle, "review.py", ".", "--baseline", str(baseline))
    require(lifecycle_result == lifecycle_manifest["verification"] and lifecycle_result["guest_only"]
            and load(lifecycle / "expected-release.json") == release_manifest,
            "Selected lifecycle recovery differs or has another scope")

    public, public_manifest = open_packet(
        evidence, work, "release-selected-execution-coverage", "public-coverage.tar.xz",
        "manifest.json", ("source",), subject,
    )
    public_result = json_check(
        public, "review_public_coverage.py", ".",
        str(evidence / "release-conformance/release-conformance-evidence.tar.xz"),
        str(root / "coverage-release-candidate.json.gz"),
    )
    require(public_result == public_manifest["verification"] and
            load(public / "release-manifest.json") == release_manifest,
            "Selected public coverage differs or uses another release")

    composition, composition_manifest = open_packet(
        evidence, work, "release-selected-migration-composition", "migration-composition.tar.xz",
        "manifest.json", ("source",), subject,
    )
    composition_result = json_check(
        composition, "review_composition.py", ".",
        str(evidence / "release-profile-migration-chain/profile-migration-chain.tar.xz"),
        str(evidence / "release-approved-migration-continuation/approved-migration-continuation.tar.xz"),
    )
    require(composition_result == composition_manifest["verification"] and composition_result["guest_only"]
            and load(composition / "release-manifest.json") == release_manifest,
            "Selected migration composition differs or has another scope")

    preview, preview_manifest = open_packet(
        evidence, work, "release-main-integration-preview", "integration-preview.tar.xz",
        "manifest.json", ("source",), subject,
    )
    preview_result = json_check(
        preview, "review-package-preview.py", ".",
        str(evidence / "release-conformance/release-conformance-evidence.tar.xz"),
    )
    require(preview_result == preview_manifest["verification"] and not preview_result["production_qualification"]
            and load(preview / "selected-release-manifest.json") == release_manifest,
            "Release integration preview differs or was recorded as production qualification")

    preview_kit, preview_kit_manifest = open_packet(
        evidence, work, "release-integration-deployment-preview", "deployment-preview.tar.xz",
        "manifest.json", ("source",), subject,
    )
    preview_kit_result = json_check(preview_kit, "verify_preview_kit.py", ".", str(root))
    release_preview = {key: preview_result["preview"][key] for key in ("commit", "tree")}
    require(preview_kit_result == preview_kit_manifest["verification"]
            and preview_kit_result["preview"] == release_preview
            and not preview_kit_result["production_qualification"],
            "Versioned deployment preview differs or was recorded as production qualification")

    preview_guest, preview_guest_manifest = open_packet(
        evidence, work, "release-integration-preview-guest", "guest-campaign.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    preview_guest_result = json_check(preview_guest, "recompute.py")
    # The archived kit preserves its complete original spec path.
    preview_contract = preview_kit / "staging/specs" / root.name / "inputs/performance.json"
    require(preview_guest_result == preview_guest_manifest["verification"]
            and preview_guest_result == load(preview_guest / "results.json")
            and preview_guest_result["source"] == release_preview
            and preview_guest_result["endpoint"] == preview_kit_result["endpoint"]
            and binding(preview_guest / "performance.json") == binding(preview_contract)
            and binding(preview_guest / "review-only.json") == preview_guest_manifest["review_only_receipt"]
            and preview_guest_result["diagnostic_guest_only"]
            and not preview_guest_manifest["production_qualification"],
            "Versioned preview guest campaign evidence differs")

    correspondence, correspondence_manifest = open_packet(
        evidence, work, "release-integration-preview-correspondence", "preview-correspondence.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    correspondence_result = json_check(correspondence, "review-captures.py", ".", str(evidence))
    require(correspondence_result == correspondence_manifest["verification"]
            and correspondence_result["preview"] == release_preview
            and correspondence_result["whole_source_correspondence"] == "open"
            and not correspondence_result["production_qualification"],
            "Packaged compiler correspondence evidence differs")

    replay_counter, replay_counter_manifest = open_packet(
        evidence, work, "release-integration-preview-replay-counter", "replay-counter.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    replay_counter_result = json_check(replay_counter, "review-counter.py", ".", str(evidence))
    require(replay_counter_result == replay_counter_manifest["verification"]
            and replay_counter_result["preview"] == release_preview
            and replay_counter_result["audited_replay_functions_related"] == 14
            and replay_counter_result["whole_source_correspondence"] == "open"
            and not replay_counter_result["production_qualification"],
            "Packaged replay counter correspondence evidence differs")

    replay_dependencies, replay_dependencies_manifest = open_packet(
        evidence, work, "release-integration-preview-replay-dependencies", "replay-dependencies.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    replay_dependencies_result = json_check(replay_dependencies, "review-dependencies.py", ".", str(evidence))
    require(replay_dependencies_result == replay_dependencies_manifest["verification"]
            and replay_dependencies_result["preview"] == release_preview
            and replay_dependencies_result["archived_entries"] == 117
            and replay_dependencies_result["whole_source_correspondence"] == "open"
            and not replay_dependencies_result["production_qualification"],
            "Packaged replay dependency correspondence evidence differs")

    preview_language, preview_language_manifest = open_packet(
        evidence, work, "release-integration-preview-language", "preview-language.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    preview_language_result = json_check(preview_language, "review-language.py", ".", str(evidence))
    require(preview_language_result == preview_language_manifest["verification"]
            and preview_language_result["preview"] == release_preview
            and preview_language_result["archived_entries"] == 75
            and preview_language_result["whole_source_correspondence"] == "open"
            and not preview_language_result["production_qualification"],
            "Packaged language correspondence evidence differs")

    preview_upgrade, preview_upgrade_manifest = open_packet(
        evidence, work, "release-integration-preview-upgrade", "preview-upgrade.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    preview_upgrade_result = json_check(preview_upgrade, "review-upgrade.py", ".", str(evidence))
    require(preview_upgrade_result == preview_upgrade_manifest["verification"]
            and preview_upgrade_result["preview"] == release_preview
            and preview_upgrade_result["restored_event_position"] == 10
            and preview_upgrade_result["whole_source_correspondence"] == "open"
            and not preview_upgrade_result["production_qualification"],
            "Versioned preview upgrade evidence differs")

    preview_interruption, preview_interruption_manifest = open_packet(
        evidence, work, "release-integration-preview-journal-interruption", "preview-journal-interruption.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    preview_interruption_result = json_check(preview_interruption, "review-interruption.py", ".", str(evidence))
    require(preview_interruption_result == preview_interruption_manifest["verification"]
            and preview_interruption_result["preview"] == release_preview
            and preview_interruption_result["archived_ext4_prefixes"] == 102
            and preview_interruption_result["whole_source_correspondence"] == "open"
            and not preview_interruption_result["production_qualification"],
            "Versioned preview guest interruption evidence differs")

    preview_inventory, preview_inventory_manifest = open_packet(
        evidence, work, "release-integration-preview-journal-inventory", "preview-journal-inventory.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    preview_inventory_result = json_check(preview_inventory, "review-inventory.py", ".")
    require(preview_inventory_result == preview_inventory_manifest["verification"]
            and preview_inventory_result["preview"] == release_preview
            and preview_inventory_result["restores_per_run"] == 512
            and preview_inventory_result["repetitions"] == 2
            and preview_inventory_result["whole_source_correspondence"] == "open"
            and not preview_inventory_result["production_qualification"],
            "Versioned preview Journal inventory review differs")

    preview_session, preview_session_manifest = open_packet(
        evidence, work, "release-integration-preview-session", "preview-session-correspondence.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    preview_session_result = json_check(preview_session, "session-captures.py", ".")
    require(preview_session_result == preview_session_manifest["verification"]
            and preview_session_result["preview"] == release_preview
            and preview_session_result["compiler_bodies_per_profile"] == 119
            and len(preview_session_result["reproduced_archived_checks"]) == 8
            and preview_session_result["whole_source_correspondence"] == "open"
            and not preview_session_result["production_qualification"],
            "Versioned preview Session correspondence differs")

    preview_store_retry, preview_store_retry_manifest = open_packet(
        evidence, work, "release-integration-preview-store-retry", "preview-store-retry.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    preview_store_retry_result = json_check(preview_store_retry, "review.py", ".")
    require(preview_store_retry_result == preview_store_retry_manifest["verification"]
            and preview_store_retry_result["preview"] == release_preview
            and preview_store_retry_result["projection"]["recognized_event_blocks"] == 163
            and preview_store_retry_result["kernel"]["checked_roots"] == 13
            and len(preview_store_retry_result["native_recovery_cases"]) == 6
            and preview_store_retry_result["whole_source_correspondence"] == "open"
            and not preview_store_retry_result["production_qualification"],
            "Versioned preview Store retry certificate differs")

    preview_fresh_publication, preview_fresh_publication_manifest = open_packet(
        evidence, work, "release-integration-preview-fresh-publication", "preview-fresh-publication.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    preview_fresh_publication_result = json_check(preview_fresh_publication, "review.py", ".")
    require(preview_fresh_publication_result == preview_fresh_publication_manifest["verification"]
            and preview_fresh_publication_result["preview"] == release_preview
            and preview_fresh_publication_result["projection"]["compiler_bodies"] == 12
            and preview_fresh_publication_result["kernel"]["checked_roots"] == 26
            and len(preview_fresh_publication_result["native_publication_cases"]) == 6
            and len(preview_fresh_publication_result["native_schedule_cases"]) == 2
            and preview_fresh_publication_result["whole_source_correspondence"] == "open"
            and not preview_fresh_publication_result["production_qualification"],
            "Versioned preview fresh-publication certificate differs")

    preview_serialized_publication, preview_serialized_publication_manifest = open_packet(
        evidence, work, "release-integration-preview-serialized-publication", "preview-serialized-publication.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    preview_serialized_publication_result = json_check(preview_serialized_publication, "review.py", ".")
    require(preview_serialized_publication_result == preview_serialized_publication_manifest["verification"]
            and preview_serialized_publication_result["preview"] == release_preview
            and preview_serialized_publication_result["projection"]["compiler_bodies"] == 7
            and preview_serialized_publication_result["kernel"]["checked_roots"] == 29
            and preview_serialized_publication_result["native"]["events"] == 10
            and preview_serialized_publication_result["trace_totals"]["exclusive_writer_barrier"] == 10
            and preview_serialized_publication_result["whole_source_correspondence"] == "open"
            and not preview_serialized_publication_result["production_qualification"],
            "Versioned preview serialized publication evidence differs")

    preview_resident_barrier, preview_resident_barrier_manifest = open_packet(
        evidence, work, "release-integration-preview-resident-barrier", "preview-resident-barrier.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    preview_resident_barrier_result = json_check(preview_resident_barrier, "review.py", ".")
    require(preview_resident_barrier_result == preview_resident_barrier_manifest["verification"]
            and preview_resident_barrier_result["preview"] == release_preview
            and preview_resident_barrier_result["projection"]["compiler_bodies"] == 5
            and preview_resident_barrier_result["kernel"]["checked_roots"] == 19
            and preview_resident_barrier_result["packaged_resident_replay"]["resident_failure_schedules"] == 4
            and preview_resident_barrier_result["whole_source_correspondence"] == "open"
            and not preview_resident_barrier_result["production_qualification"],
            "Versioned preview resident-barrier evidence differs")

    preview_delivery_composition, preview_delivery_composition_manifest = open_packet(
        evidence, work, "release-integration-preview-delivery-composition", "preview-delivery-composition.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    preview_delivery_composition_result = json_check(preview_delivery_composition, "review.py", ".")
    require(preview_delivery_composition_result == preview_delivery_composition_manifest["verification"]
            and preview_delivery_composition_result["preview"] == release_preview
            and preview_delivery_composition_result["projection"]["compiler_bodies"] == 18
            and preview_delivery_composition_result["kernel"]["checked_roots"] == 39
            and preview_delivery_composition_result["native"]["archived_action_and_observation_cases"] == 6
            and preview_delivery_composition_result["native"]["archived_migration_cases"] == 10
            and len(preview_delivery_composition_result["native"]["same_state_late_head_cases"]) == 2
            and preview_delivery_composition_result["whole_source_correspondence"] == "open"
            and not preview_delivery_composition_result["production_qualification"],
            "Versioned preview delivery composition evidence differs")

    prepare_race, prepare_race_manifest = open_packet(
        evidence, work, "release-integration-preview-prepare-race", "preview-prepare-race.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    prepare_race_result = json_check(prepare_race, "review.py", ".")
    require(prepare_race_result == prepare_race_manifest["verification"]
            and prepare_race_result["preview"] == release_preview
            and prepare_race_result["packaged_executable"] == preview_delivery_composition_result["packaged_executable"]
            and prepare_race_result["native"]["schedules"] == 36
            and prepare_race_result["native"]["same_state_writer_refusals"] == 12
            and prepare_race_result["native"]["changed_state_writer_refusals"] == 12
            and prepare_race_result["native"]["command_only_writer_refusals"] == 6
            and prepare_race_result["native"]["fresh_process_reestablishments"] == 36
            and prepare_race_result["whole_source_correspondence"] == "open"
            and not prepare_race_result["production_qualification"],
            "Versioned preview concurrent Session preparation evidence differs")

    preview_storage_latency, preview_storage_latency_manifest = open_packet(
        evidence, work, "release-integration-preview-storage-latency", "preview-storage-latency.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    require(binding(preview_storage_latency / "expected-products.json")
            == binding(preview_guest / "frozen/n256-h8.json")
            and all(binding(preview_storage_latency / "previous" / trial / file)
                    == binding(preview_guest / trial / file)
                    for trial in ("03-n256-h8", "06-n256-h8")
                    for file in ("result.json", "products.json")),
            "Versioned preview storage latency baseline differs")
    preview_storage_latency_result = json_check(preview_storage_latency, "analyze.py", ".")
    require(preview_storage_latency_result == preview_storage_latency_manifest["verification"]
            and preview_storage_latency_result["source"] == release_preview
            and preview_storage_latency_result["observations_verified"] == 544
            and preview_storage_latency_result["products_verified"] == 2768
            and preview_storage_latency_result["limit_ns"] == 65000000
            and preview_storage_latency_result["fresh_recoveries_without_append"] == 4
            and not preview_storage_latency_result["production_qualification"],
            "Versioned preview storage latency comparison differs")

    deployment_rehearsal, deployment_rehearsal_manifest = open_packet(
        evidence, work, "release-integration-preview-deployment-review", "preview-deployment-review.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    # Reproduce the archived rejection controls with their pinned reviewer.
    rehearsal_scope = work / "archived-deployment-rehearsal"
    rehearsal_inputs = rehearsal_scope / "inputs"
    rehearsal_inputs.mkdir(parents=True)
    (rehearsal_inputs / "verify-release-deployment.py").write_bytes(
        (deployment_rehearsal / "verify-release-deployment.py").read_bytes())
    (rehearsal_inputs / "verify-device-recovery.py").write_bytes(
        (root / "inputs/verify-device-recovery.py").read_bytes())
    deployment_rehearsal_result = json_check(
        deployment_rehearsal, "check-rehearsal.py", ".", str(rehearsal_scope),
    )
    require(deployment_rehearsal_result == deployment_rehearsal_manifest["verification"]
            and deployment_rehearsal_result["preview"] == release_preview
            and deployment_rehearsal_result["host"] == load(preview_guest / "review-only.json")
            and deployment_rehearsal_result["device_rehearsal_cases"] == 10
            and len(deployment_rehearsal_result["rejected_controls"]) == 7
            and not deployment_rehearsal_result["production_qualification"],
            "Combined deployment review rehearsal differs")
    capture_checks = runpy.run_path(str(root / "inputs/verify-device-recovery.py"))
    review_device = runpy.run_path(str(root / "inputs/verify-release-deployment.py"))["review_device"]
    live_manual = review_device(
        deployment_rehearsal / "rehearsal", load(deployment_rehearsal / "expected-deployment.json"),
        release_preview, capture_checks,
    )
    require(live_manual == load(deployment_rehearsal / "combined-review.json")["device"],
            "Live review of manually recorded device receipts differs")


    preview_inventory, preview_inventory_manifest = open_packet(
        evidence, work, "release-integration-preview-execution-coverage", "preview-execution-coverage.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    preview_inventory_result = json_check(preview_inventory, "review.py", ".", str(root))
    require(preview_inventory_result == preview_inventory_manifest["verification"]
            and preview_inventory_result["preview"] == release_preview
            and binding(preview_inventory / "integration-results.json") == binding(preview / "comparison.json")
            and all(binding(preview_inventory / "language-results" / name) == binding(preview_language / name)
                    for name in ("integer-evaluation.json", "selective-evaluation.json",
                                 "query-membership.json", "exact-rounding.json"))
            and preview_inventory_result["packaged_rust_files"] == 70
            and preview_inventory_result["native_consumer"]["tests"] == 143
            and sum(suite["cases"] for suite in preview_inventory_result["suites"].values()) == 1572
            and preview_inventory_result["whole_source_correspondence"] == "open"
            and not preview_inventory_result["production_qualification"],
            "Versioned preview compiler and execution coverage differs")

    preview_field_history, preview_field_history_manifest = open_packet(
        evidence, work, "release-integration-preview-field-history", "preview-field-history.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    preview_field_history_result = json_check(preview_field_history, "review.py", ".")
    require(preview_field_history_result == preview_field_history_manifest["verification"]
            and preview_field_history_result["preview"] == release_preview
            and binding(preview_field_history / "ResidentCache.lean")
                == binding(preview_resident_barrier / "ResidentCache.lean")
            and preview_field_history_result["projection"]["compiler_bodies"] == 11
            and preview_field_history_result["kernel"]["checked_roots"] == 36
            and set(preview_field_history_result["native"]["profiles"]) == {"legacy", "v2"}
            and all(profile["resident_query_comparisons"] == 5130
                    and profile["fresh_query_comparisons"] == 1026
                    for profile in preview_field_history_result["native"]["profiles"].values())
            and preview_field_history_result["whole_source_correspondence"] == "open"
            and not preview_field_history_result["production_qualification"],
            "Versioned preview field history evidence differs")

    preview_field_locators, preview_field_locators_manifest = open_packet(
        evidence, work, "release-integration-preview-field-locators", "preview-field-locators.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    preview_field_locators_result = json_check(preview_field_locators, "review.py", ".")
    require(preview_field_locators_result == preview_field_locators_manifest["verification"]
            and preview_field_locators_result["preview"] == release_preview
            and all(binding(preview_field_locators / excerpt) == binding(preview_field_history / excerpt)
                    for excerpt in ("version.mir.txt", "drop.mir.txt", "removal.mir.txt"))
            and preview_field_locators_result["projection"]["compiler_bodies"] == 5
            and preview_field_locators_result["kernel"]["checked_roots"] == 19
            and preview_field_locators_result["control_wrong_compiled_offset_rejected"]
            and set(preview_field_locators_result["native"]["profiles"]) == {"legacy", "v2"}
            and all(profile["resident_query_comparisons"] == 19890
                    and profile["fresh_query_comparisons"] == 2210
                    for profile in preview_field_locators_result["native"]["profiles"].values())
            and preview_field_locators_result["whole_source_correspondence"] == "open"
            and not preview_field_locators_result["production_qualification"],
            "Versioned preview field locator evidence differs")

    preview_reference_intervals, preview_reference_intervals_manifest = open_packet(
        evidence, work, "release-integration-preview-reference-intervals", "preview-reference-intervals.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    preview_reference_intervals_result = json_check(preview_reference_intervals, "review.py", ".")
    require(preview_reference_intervals_result == preview_reference_intervals_manifest["verification"]
            and preview_reference_intervals_result["preview"] == release_preview
            and preview_reference_intervals_result["compiler"]["compiler_bodies"] == 7
            and preview_reference_intervals_result["compiler"]["exclusive_retirement_control_rejected"]
            and preview_reference_intervals_result["kernel"]["checked_roots"] == 9
            and preview_reference_intervals_result["native"]["profile_runs"] == 6
            and preview_reference_intervals_result["native"]["replay_intervals"] == 156
            and preview_reference_intervals_result["whole_source_correspondence"] == "open"
            and not preview_reference_intervals_result["production_qualification"],
            "Versioned preview reference interval evidence differs")

    preview_device_capture, preview_device_capture_manifest = open_packet(
        evidence, work, "release-integration-preview-device-capture", "preview-device-capture.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    preview_device_capture_result = json_check(preview_device_capture, "review-kit.py", ".")
    require(preview_device_capture_result == preview_device_capture_manifest["verification"]
            and preview_device_capture_result["preview"] == release_preview
            and preview_device_capture_result["cases"] == 11
            and preview_device_capture_result["direct_recovery_responses"] == 6
            and preview_device_capture_result["combined_guest_latency_passing"] == 2
            and not preview_device_capture_result["production_qualification"],
            "Versioned preview portable device capture evidence differs")

    # File-only transport omits the empty snapshots of an interrupted creation.
    device_manifest = preview_device_capture / "device.json"
    device_profile = load(device_manifest)
    case_root = preview_device_capture / "cases"
    (case_root / "device.json").write_bytes(device_manifest.read_bytes())
    for name in device_profile["cases"]:
        for snapshot in ("before-recovery", "after-recovery"):
            (case_root / name / snapshot).mkdir(exist_ok=True)
    live_device = review_device(case_root, device_profile["deployment"], release_preview, capture_checks)
    archived_device = load(preview_device_capture / "combined-rehearsal.json")["device"]
    live_cases = live_device["cases"]
    require(len(live_cases) == 11 and all("native_capture" in case for case in live_cases.values())
            and {key: value for key, value in live_device.items() if key != "cases"}
            == {key: value for key, value in archived_device.items() if key != "cases"}
            and {name: {key: value for key, value in case.items() if key != "native_capture"}
                 for name, case in live_cases.items()} == archived_device["cases"],
            "Live review of the archived native device receipts differs")

    preview_strict_codec, preview_strict_codec_manifest = open_packet(
        evidence, work, "release-integration-preview-strict-codec", "preview-strict-codec.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    preview_strict_codec_result = json_check(preview_strict_codec, "review.py", ".")
    require(preview_strict_codec_result == preview_strict_codec_manifest["verification"]
            and preview_strict_codec_result["preview"] == release_preview
            and preview_strict_codec_result["compiler"]["parser_budget"] == 127
            and preview_strict_codec_result["compiler"]["store_routes"] == 3
            and preview_strict_codec_result["kernel"]["checked_roots"] == 12
            and preview_strict_codec_result["native"]["eligible_embedded_roundtrips"] == 44655
            and preview_strict_codec_result["whole_source_correspondence"] == "open"
            and not preview_strict_codec_result["production_qualification"],
            "Versioned preview strict JSON reader evidence differs")

    preview_consumer, preview_consumer_manifest = open_packet(
        evidence, work, "release-integration-preview-consumer", "preview-consumer.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    preview_consumer_result = json_check(preview_consumer, "verify-preview-consumer.py", ".")
    require(preview_consumer_result == preview_consumer_manifest["verification"]
            and preview_consumer_result["preview"] == release_preview
            and preview_consumer_result["ordinary_models"] == 15
            and preview_consumer_result["safety_models"] == 5
            and preview_consumer_result["locked_non_core_packages"] == 105
            and preview_consumer_result["test_suites"] == {
                "ci": {"passed": 757, "skipped": 5}, "workflow": {"passed": 93, "skipped": 7},
            }
            and binding(preview_consumer / "consumer-v0170-adoption.patch") == binding(
                evidence / "release-integration-preview-consumer/consumer-v0170-adoption.patch")
            and preview_consumer_result["full_workflow_checks"] == {"506": 39, "507": 61}
            and preview_consumer_result["wheel_reproduces_tested_binaries"]
            and not preview_consumer_result["production_qualification"],
            "Versioned preview downstream consumer evidence differs")

    native_coverage, native_coverage_manifest = open_packet(
        evidence, work, "release-selected-native-coverage", "native-coverage.tar.xz",
        "manifest.json", ("source",), subject,
    )
    native_coverage_result = json_check(native_coverage, "verify_published.py", ".")
    require(native_coverage_result == native_coverage_manifest["verification"] and
            binding(native_coverage / "catalog.json.gz") == binding(root / "coverage-release-candidate.json.gz"),
            "Native coverage differs from the selected catalog")

    preview_proof, preview_proof_manifest = open_packet(
        evidence, work, "release-integration-preview-proofs", "preview-proofs.tar.xz",
        "manifest.json", ("source",), subject,
    )
    preview_proofs = json_check(preview_proof, "verify_rechecked.py", ".", str(evidence))
    require(preview_proofs == preview_proof_manifest["verification"] and preview_proofs["preview"] == release_preview
            and preview_proofs["whole_source_correspondence"] == "open",
            "Preview proof transport differs or overstates its correspondence scope")

    preview_full, preview_full_manifest = open_packet(
        evidence, work, PREVIEW_FULL_PACKET, "full-release-check.tar.xz",
        "manifest.json", ("source",), subject,
    )
    preview_full_result = json_check(
        preview_full, "verify-preview-full-check.py", ".", str(Path(__file__).resolve()), str(preview),
    )
    require(preview_full_result == preview_full_manifest["verification"]
            and preview_full_result["preview"] == preview_result["preview"]
            and not preview_full_result["production_qualification"],
            "Versioned preview release gate evidence differs")

    row_history, row_history_manifest = open_packet(
        evidence, work, "release-integration-preview-row-history", "preview-row-history.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    row_history_result = json_check(row_history, "review.py", ".")
    require(row_history_result == row_history_manifest["verification"]
            and row_history_result["preview"] == release_preview
            and row_history_result["release_binary"] == binding(
                preview_full / "dist/behavior-0.17.0-x86_64-linux-musl")
            and row_history_result["checked_kernel_roots"] == 13
            and row_history_result["compiler_sections"] == 29
            and row_history_result["native_temporal_row_products"] == 7616
            and row_history_result["whole_source_correspondence"] == "open"
            and not row_history_result["production_qualification"],
            "Versioned preview historical row evidence differs")

    preview_hosted, preview_hosted_manifest = open_packet(
        evidence, work, "release-integration-preview-hosted", "preview-hosted.tar.xz",
        "manifest.json", ("preview",), release_preview,
    )
    preview_hosted_result = json_check(preview_hosted, "verify_hosted.py", ".", str(Path(__file__).resolve()))
    require(preview_hosted_result == preview_hosted_manifest["verification"]
            and preview_hosted_result["preview"] == release_preview
            and preview_hosted_result["canonical_prior"] == preview_full_result
            and len(preview_hosted_result["hosted_checkout_checks"]) == 4
            and len(preview_hosted_result["hosted_package_steps"]) == 4
            and preview_hosted_result["exact_distribution_assets"] == 4
            and preview_hosted_result["resolved_consumer_crates"] == 4
            and binding(preview_hosted / "runbook-link.patch") == binding(
                evidence / "release-integration-preview-hosted/runbook-link.patch")
            and not preview_hosted_result["production_qualification"],
            "Versioned preview hosted source reproduction differs")

    timing, manifest = open_packet(
        evidence, work, "release-worker-placement", "worker-placement.tar.xz",
        "manifest.json", ("result", "source"), subject,
    )
    placement = json_check(timing, "analyze.py", ".")
    require(placement == manifest["result"] and placement["scope"] == "guest CPU placement diagnostic",
            "Guest worker placement review differs")
    for trial in timing.glob("0*-cpu*/diagnostic.json"):
        require(load(trial)["endpoint"] == endpoint, f"Worker placement uses another endpoint: {trial.parent.name}")

    prepared, template = open_packet(
        evidence, work, "release-prepared-template-observations", "prepared-template-observations.tar.xz",
        "manifest.json", ("source",), subject,
    )
    migration, reconciliation = open_packet(
        evidence, work, "release-selected-migration-reconciliation", "migration-reconciliation.tar.xz",
        "manifest.json", ("source",), subject,
    )
    for directory in (prepared, migration):
        require((directory / "source.txt").read_text().splitlines() ==
                [subject["commit"], subject["tree"]], f"Compiler input source differs: {directory.name}")
    require(template["P3"] == "open", "Prepared row evidence does not close P3")
    migration_proof = reconciliation["compiler_and_kernel_verification"]

    invocation, observation_manifest = open_packet(
        evidence, work, "release-invocation-observations", "invocation-observations.tar.xz",
        "manifest.json", ("source",), subject,
    )
    observation_proof = observation_manifest["verification"]
    require((invocation / "source.txt").read_text().splitlines() ==
            [subject["commit"], subject["tree"]], "Invocation compiler input source differs")
    comparison = json_check(invocation, "probe.py", "--records", "observation-pairs.jsonl")
    require(comparison == observation_proof["native_probe"], "Invocation byte comparison differs")
    if lean:
        checked = subprocess.check_output(["bash", "check.sh", str(lean.resolve())],
                                          cwd=prepared, text=True, timeout=120)
        claim_count = template["compiler_path_claims"] + template["model_claims"]
        require(f"Fresh kernel checked {claim_count} declared claims" in checked
                and "Kernel rejected the switched bound-target observation branch" in checked,
                "Prepared row proof replay differs")
        require(json_check(migration, "verify.py", "--lean", str(lean.resolve())) == migration_proof,
                "Migration proof replay differs")
        require(json_check(invocation, "verify.py", "--lean", str(lean.resolve())) == observation_proof,
                "Invocation observation proof replay differs")

    return {
        "downstream": {"python_tests": consumer_result["python_tests"],
                       "ordinary_models": consumer_result["ordinary_models"],
                       "safety_models": consumer_result["safety_models"],
                       "cli_sha256": consumer_result["tested_binaries"]["behavior"],
                       "adoption_scope": consumer_result["downstream_scope"]},
        "guest_recovery": {
            "snapshot_cases": sum(len(cases) for cases in snapshot_result["native_snapshots"].values()),
            "snapshot_controls": len(snapshot_result["controls_refused"]),
            "ext4_prefixes": sum(case["prefixes"] for case in replay["cases"].values()),
            "ext4_images_rechecked": inspect_images,
            "enospc_scenarios_per_run": pressure["attempts_per_run"],
            "enospc_runs": pressure["native_runs"],
            "selected_lifecycle": {key: lifecycle_result[key] for key in
                                   ("restart_processes", "verified_events", "command_occurrences",
                                    "delivery_failures", "exact_original_files", "exact_reports",
                                    "changed_reply_rejected")},
        },
        "selected_public_coverage": {key: public_result[key] for key in
                                     ("exact_cases", "directly_exercised_callables", "inventory_callables",
                                      "catalog_sources", "schemas", "families", "controls_rejected")},
        "selected_migration_composition": {key: composition_result[key] for key in
                                           ("campaigns", "separate_ext4_devices", "truncated_result_rejected")},
        "release_integration_preview": preview_result,
        "versioned_preview_full_release": preview_full_result,
        "versioned_preview_correspondence": correspondence_result,
        "versioned_preview_journal_inventory": preview_inventory_result,
        "versioned_preview_session": preview_session_result,
        "versioned_preview_store_retry": preview_store_retry_result,
        "versioned_preview_fresh_publication": preview_fresh_publication_result,
        "versioned_preview_serialized_publication": preview_serialized_publication_result,
        "versioned_preview_resident_barrier": preview_resident_barrier_result,
        "versioned_preview_delivery_composition": preview_delivery_composition_result,
        "versioned_preview_prepare_race": prepare_race_result,
        "versioned_preview_storage_latency": preview_storage_latency_result,
        "versioned_preview_deployment_review": deployment_rehearsal_result,
        "versioned_preview_execution_coverage": preview_inventory_result,
        "versioned_preview_field_history": preview_field_history_result,
        "versioned_preview_field_locators": preview_field_locators_result,
        "versioned_preview_reference_intervals": preview_reference_intervals_result,
        "versioned_preview_device_capture": {
            **preview_device_capture_result,
            "live_review_bound_native_cases": len(live_cases),
        },
        "versioned_preview_strict_codec": preview_strict_codec_result,
        "versioned_preview_consumer": preview_consumer_result,
        "versioned_preview_row_history": row_history_result,
        "versioned_preview_hosted_checkout": preview_hosted_result,
        "versioned_preview_interruption": {
            "preview": preview_interruption_result["preview"],
            "archived_ext4_prefixes": preview_interruption_result["archived_ext4_prefixes"],
            "ext4_recoveries": preview_interruption_result["ext4_recoveries"],
            "enospc_runs": preview_interruption_result["enospc_runs"],
            "enospc_scenarios_per_run": preview_interruption_result["enospc_scenarios_per_run"],
            "partial_writes_per_run": preview_interruption_result["partial_writes_per_run"],
            "whole_source_correspondence": preview_interruption_result["whole_source_correspondence"],
        },
        "versioned_preview_upgrade": {
            "preview": preview_upgrade_result["preview"],
            "upgrade_checks": preview_upgrade_result["upgrade_checks"],
            "restored_event_position": preview_upgrade_result["restored_event_position"],
            "restored_files": preview_upgrade_result["restored_files"],
            "stale_backup_refused": preview_upgrade_result["stale_backup_refused"],
            "whole_source_correspondence": preview_upgrade_result["whole_source_correspondence"],
        },
        "versioned_preview_language": {
            "preview": preview_language_result["preview"],
            "archived_entries": preview_language_result["archived_entries"],
            "comparison_totals": preview_language_result["comparison_totals"],
            "checked_lean_roots": preview_language_result["checked_lean_roots"],
            "complete_public_observations": preview_language_result["complete_public_observations"],
            "whole_source_correspondence": preview_language_result["whole_source_correspondence"],
        },
        "versioned_preview_replay_dependencies": {
            "preview": replay_dependencies_result["preview"],
            "archived_entries": replay_dependencies_result["archived_entries"],
            "comparison_totals": replay_dependencies_result["comparison_totals"],
            "arithmetic_roots": len(replay_dependencies_result["arithmetic_proof"]["roots"]),
            "whole_source_correspondence": replay_dependencies_result["whole_source_correspondence"],
        },
        "versioned_preview_replay_counter": {
            "preview": replay_counter_result["preview"],
            "audited_replay_functions_related": replay_counter_result["audited_replay_functions_related"],
            "compiled_replay_reports": replay_counter_result["compiled"]["package"],
            "lean_roots": len(replay_counter_result["lean"]["roots"]),
            "whole_source_correspondence": replay_counter_result["whole_source_correspondence"],
        },
        "versioned_preview_guest": {
            "preview": preview_guest_result["source"],
            "p95_limit_ns": LIMIT,
            "p95_ns": preview_guest_result["guest"]["p95_ns"],
            "passing": preview_guest_result["guest"]["passing"],
            "measured": len(preview_guest_result["guest"]["p95_ns"]),
            "exact_products": preview_guest_result["products"],
            "exact_observations": preview_guest_result["original_observations"],
            "resident_restarts": preview_guest_result["resident_restarts"],
            "prefix_restarts": preview_guest_result["prefix_restarts"],
            "guest_only": preview_guest_result["diagnostic_guest_only"],
        },
        "versioned_preview_proofs": preview_proofs,
        "versioned_deployment_preview": {key: preview_kit_result[key] for key in
                                        ("preview", "endpoint", "p95_limit_ns", "product_comparison",
                                         "changed_target_refused", "production_qualification")},
        "selected_native_coverage": {key: native_coverage_result[key] for key in
                                     ("test_results", "mapped_sources", "catalog_sources", "families")},
        "guest_worker_placement": {
            "p95_ns": [row["p95_ns"] for row in placement["trials"]],
            "placement_screen_met": placement["placement_screen_met"],
        },
        "scoped_reuse_recovery_and_observation_proofs": {
            "prepared_row_claims": template["compiler_path_claims"] + template["model_claims"],
            "migration_claims": migration_proof["compiler_paths"] + migration_proof["model_claims"],
            "invocation_claims": observation_proof["compiler_paths"] + observation_proof["model_claims"],
            "invocation_comparison_pairs": comparison["pairs"],
            "review": "fresh-replay" if lean else "recorded",
        },
    }


def run(root, dist=None, lean=None, inspect_images=False):
    evidence = root / "evidence"
    doc = load(root / "inputs/performance.json")
    selection = doc["selected_release_campaign"]
    require(selection["production_host_qualification"] == "pending", "Unexpected production qualification state")
    verify = runpy.run_path(str(root / "inputs/verify-performance-campaign.py"))["verify"]
    verified = verify(root, doc)
    subject = verified["subject"]
    require(verified["p95_limit_ns"] == LIMIT, "Production p95 limit differs")
    diagnostics = selection["observed_guest_environments"]
    require(set(diagnostics) == {"backend-predecessor-guest"}, "Unexpected guest receipt inventory")
    guest_reference = diagnostics["backend-predecessor-guest"]
    package_root = evidence / "release-backend-predecessor"
    published = load(package_root / "manifest.json")
    rebuild_root = evidence / "release-predecessor-closeout"
    rebuild = load(rebuild_root / "rebuild-manifest.json")
    for receipt in (published, rebuild):
        require({key: receipt["source"][key] for key in subject} == subject, "A release receipt belongs to another source")
    tasks = (root / "tasks.md").read_text()
    open_roots = [f"P{index}" for index in range(1, 9) if f"- [ ] T{index + 38:03d} " in tasks]
    require(open_roots == [f"P{index}" for index in range(1, 9)], "Proof task status changed; review the new release evidence")
    with tempfile.TemporaryDirectory(prefix="core-selected-release-") as name:
        work = Path(name)
        pack = work / "package"
        restored = work / "rebuild"
        guest = work / "guest"
        extract(package_root / published["archive"]["file"], published["archive"], pack)
        extract(rebuild_root / rebuild["archive"]["file"], rebuild["archive"], restored)
        guest_manifest = load(root / guest_reference["manifest"])
        extract(root / guest_reference["archive"], guest_manifest["archive"], guest)
        release_manifest = check_package(pack, published, subject, None)
        require(release_manifest == load(root / selection["release_manifest"]["path"]), "Deployment kit uses another release manifest")
        matches = check_rebuild(restored, rebuild, published, subject)
        replay = check_guest(guest, subject, verified)
        proof = (pack / "proof-check.log").read_text()
        require(f"Fresh default kernel accepted {published['checked_kernel_roots']} roots" in proof,
                "Predecessor proof receipt differs")
        if lean:
            path = str(lean.resolve())
            require(lean.name == "lean" and "4.30.0" in subprocess.check_output([path, "--version"], text=True),
                    "Expected the Lean 4.30.0 executable")
            subprocess.run(["bash", "check.sh"], cwd=pack,
                           env=dict(os.environ, PATH=str(lean.resolve().parent) + ":" + os.environ["PATH"]),
                           check=True, stdout=subprocess.DEVNULL, timeout=120)
        supplemental = check_supplemental(
            root, work, subject, verified["endpoint"], release_manifest, lean, inspect_images,
        )
        require(supplemental["downstream"]["cli_sha256"] ==
                published["asset_hashes"]["dist/behavior-0.16.0-x86_64-linux-musl"],
                "Consumer tested a different distribution executable")
        full_check = check_full_release(evidence, work, subject, published, release_manifest)
        if dist is not None:
            preview = supplemental["versioned_preview_full_release"]["preview"]
            checked_distributions = {
                subject["commit"]: pack / "dist",
                preview["commit"]: work / PREVIEW_FULL_PACKET / "dist",
            }
            commit = load(dist / "release-manifest.json")["commit"]
            require(isinstance(commit, str) and commit in checked_distributions,
                    "External distribution uses an unverified source")
            check_distribution(dist, checked_distributions[commit])
    return {
        "decision": "hold", "source": subject, "endpoint": verified["endpoint"],
        "canonical_quality_gates": published["canonical_release_gates"],
        "quality_tests": published["test_counts"], "independently_rebuilt_distribution_assets": len(ASSETS),
        "independent_exact_public_cli_cases": matches,
        "scoped_predecessor_proof": {"checked_roots": published["checked_kernel_roots"],
                                      "review": "fresh-replay" if lean else "recorded"},
        "guest_rehearsal": {"p95_limit_ns": LIMIT, "p95_ns": replay["guest"]["p95_ns"],
                            "passing": replay["guest"]["passing"], "measured": len(replay["guest"]["p95_ns"]),
                            "exact_products": replay["products"], "exact_restarts": replay["resident_restarts"] +
                            replay["prefix_restarts"], "guest_only": True},
        "full_release_check": full_check,
        "supplemental_evidence": supplemental,
        "open_whole_source_roots": open_roots, "production_host_and_device": "pending",
        "independent_final_acceptance": "pending", "discriminating_controls": controls(root, verify, doc),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, help="compare the extracted preview or archived candidate distribution")
    parser.add_argument("--lean", type=Path, help="optionally recheck the scoped proof with Lean 4.30.0")
    parser.add_argument("--inspect-images", action="store_true",
                        help="also replay ext4 journals with e2fsprogs on scratch images")
    parser.add_argument("--deployment", nargs=2, type=Path, metavar=("CAMPAIGN", "EXPECTED_PROFILE"),
                        help="also review the completed intended-host campaign against its separate profile")
    parser.add_argument("--device-evidence", type=Path, help="review interruption evidence with --deployment")
    args = parser.parse_args()
    try:
        require(__debug__, "Run Python with assertions enabled")
        require(args.device_evidence is None or args.deployment is not None,
                "--device-evidence requires --deployment")
        verdict = run(SCOPE, args.dist, args.lean, args.inspect_images)
        if args.deployment is not None:
            deployment = runpy.run_path(str(SCOPE / "inputs/verify-release-deployment.py"))["review"]
            verdict["deployment_evidence"] = deployment(SCOPE, *args.deployment, args.device_evidence)
    except (OSError, ValueError, KeyError, TypeError, AssertionError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Candidate evidence rejected. {error}\n")
    print(json.dumps(verdict, indent=2, sort_keys=True))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
