"""Verify the independently published source, proof receipts and comparisons."""

import hashlib
import io
import json
from math import ceil
from pathlib import Path
import re
import tarfile

FORMAT = "core038.graph-release-qualification538.v1"
DENIED = {"parameters.bin", "compression_prover_key.bin", "core.mir", "feature-before038.json", "protected-source"}


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def load_bytes(folder):
    index = json.loads((folder / "archive-index.json").read_bytes())
    assert index["format"] == FORMAT
    pieces = []
    for slot, item in enumerate(index["parts"], 1):
        assert item["name"] == f"stage538.tar.xz.part{slot:02d}"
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
            assert member.isfile() and member.name not in files and member.size <= 16 * 1024**2
            files[member.name] = data = tar.extractfile(member).read()
            assert binding(data) == index["files"][member.name]
    assert files.keys() == index["files"].keys()
    return files


def verify(folder):
    files = load_bytes(folder)

    def read(name):
        return json.loads(files[name])

    qualification = read("qualification-audit.json")
    subject = qualification["subject"]
    expected = {key: subject[key] for key in ("commit", "tree")}
    assert subject["base_tree"] == "6380aa7156439f62404ac45faeab2ddeb52e4929"
    assert expected["tree"] == "4e4d08f01c3e906771434fac7e30c6c6325212ba"
    assert not qualification["whole_core_qualified"] and not qualification["physical_deployment_qualified"]
    quality = qualification["quality"]
    canonical = read("quality/canonical-result.json")
    canonical_log = files["quality/canonical.log"]
    assert binding(canonical_log) == quality["log"]
    assert canonical["subject"] == subject and canonical["receipt"] == quality["receipt"]
    assert (canonical["receipt"]["status"], canonical["receipt"]["exit"], canonical["receipt"]["stop"]) == (
        "finished", 0, None)
    canonical_steps = (
        "cargo fmt", "clippy", "cargo test", "prepared state work", "incremental validation work",
        "cargo build", "determinism check", "boundary", "public surface", "external consumer",
        "workflows", "terms", "script tests",
    )
    assert tuple(canonical["steps"]) == tuple(quality["gates"]) == canonical_steps
    assert tuple(re.findall(rb"^gates: (.+)$", canonical_log, re.M)) == tuple(
        name.encode() for name in (*canonical_steps, "OK"))
    assert not any(b"gates: FAILED" in line for line in canonical_log.splitlines())
    assert canonical["steps"]["cargo test"]["passed"] == 1797

    guest = read("qualification-guest.json")
    assert guest["source_tree"] == expected["tree"] and guest["mount"]["fstype"] == "ext4"
    assert not guest["physical_deployment_qualified"]
    resident = qualification["resident"]
    audit = read("resident/audit.json")
    assert audit == resident["audit"] and audit["source"] == expected
    profile = read("resident/profile.json")
    contract = read("resident/performance-contract.json")
    assert contract["statistics"]["p95_limit_ns"] == audit["p95_limit_ns"] == profile["targets_ns"]["p95"] == 65_000_000
    assert audit["contract_binding"] == binding(files["resident/performance-contract.json"])
    assert audit["measured_trials"] == 5 and len(audit["trials"]) == len(profile["schedule"]) == 6
    planned = {(r["trial"], k): v for r in resident["trial_bindings"] for k, v in r["immutable_forms"].items()}
    pass_count = 0
    for result, (cell, section) in zip(audit["trials"], profile["schedule"], strict=True):
        assert result["case"] == cell and section == "candidate"
        ident = result["trial"]
        prefix = f"resident/trials/{ident}"
        for (arm, name), digest in planned.items():
            if arm == ident:
                assert binding(files[f"{prefix}/{name}"]) == digest
        timing = read(f"{prefix}/work/case/result.json")
        assert timing["full_original_eight_observations"]
        assert [timing[k] for k in ("population", "initial_history", "warmup", "sample_count")] == result["config"]
        samples = timing["samples"]
        assert samples == timing["all_samples"][timing["warmup"]:]
        ends = sorted(op["complete_ns"] for op in samples)
        assert len(ends) == result["config"][3]
        assert result["p50_ns"] == ends[ceil(len(ends) / 2) - 1]
        assert result["p95_ns"] == ends[ceil(95 * len(ends) / 100) - 1]
        assert all(op["exact_reply_history_record_support"] and op["file_syncs"] == op["directory_syncs"] == 1
                   for op in timing["all_samples"])
        assert read(f"{prefix}/products.json") == read(f"resident/expected/{cell}.json")
        restart = read(f"{prefix}/work/case/restart-result.json")
        assert restart["exact_original_response"] and restart["no_append"]
        if not result["smoke"]:
            assert timing["warmup"] == 8 and len(samples) == 128
            passed = result["p95_ns"] <= 65_000_000
            assert result["p95_target_met"] == passed
            pass_count += passed
    assert pass_count == audit["calculated_passes"]

    lifecycle = read("lifecycle/audit-result.json")
    assert lifecycle == qualification["lifecycle"] and lifecycle["source"] == expected
    assert len(lifecycle["observations"]) == sum(lifecycle["process_counts"].values()) == 16
    assert sum(case["differential_observations"] for case in lifecycle["membership"].values()) == 48
    recovered = read("restart/audit.json")
    assert recovered == qualification["restarts"] and recovered["source"] == expected
    assert len(recovered["restarts"]) == 16
    assert sum(recovered["audit_mutations_rejected"].values()) == 80
    for report in recovered["restarts"]:
        name = f"restart/trials/{report['cell']}-k{report['count']:03}"
        before, after = read(f"{name}/before.json"), read(f"{name}/after.json")
        assert before["files"] == after["files"] and before["logical_bytes"] == report["journal_bytes"]
        result = read(f"{name}/work/case/restart-result.json")
        expected_head = read(f"{name}/work/case/restart-contract.json")
        assert result["exact_original_response"] and result["no_append"] and result["history"] == expected_head["head"]
        assert result["response_sha256"] == expected_head["response_sha256"]
    package = read("package/package-result.json")
    assert package == qualification["package"]
    assert package["source"] == package["quality_commit"] == expected["commit"] and package["tree"] == expected["tree"]
    assert package["release_check"] == "pass" and package["independent_release_build"] == "byte-identical"
    assert read("package/release-manifest.json")["commit"] == expected["commit"]
    for raw, name in ((files["package/SHA256SUMS"], "SHA256SUMS"), (files["package/release-manifest.json"], "release-manifest.json")):
        assert binding(raw) == package["assets"][name]
    for line in files["package/SHA256SUMS"].decode().splitlines():
        sha, name = line.split()
        assert sha == package["assets"][name]["sha256"]
    return len(files), pass_count


if __name__ == "__main__":
    import sys
    members, passed = verify(Path(sys.argv[1]))
    print(f"Verified {members} evidence records, 16 lifecycle controls and 16 exact-prefix recoveries. Resident p95: {passed}/5.")
