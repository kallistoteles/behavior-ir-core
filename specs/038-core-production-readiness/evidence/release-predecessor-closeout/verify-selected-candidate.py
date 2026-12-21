"""Verify the selected release artifacts and reproduce the current hold decision."""

import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tarfile
import tempfile

SCOPE = Path(__file__).resolve().parents[2]
LIMIT = 65_000_000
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
    if dist:
        require({item.name for item in dist.iterdir()} == ASSETS, "Unexpected external distribution inventory")
        for name in ASSETS:
            require(binding(dist / name) == binding(directory / "dist" / name), f"External asset differs: {name}")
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


def run(root, dist=None, lean=None):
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
        release_manifest = check_package(pack, published, subject, dist)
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
        "open_whole_source_roots": open_roots, "production_host_and_device": "pending",
        "independent_final_acceptance": "pending", "discriminating_controls": controls(root, verify, doc),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, help="optionally compare an extracted candidate distribution")
    parser.add_argument("--lean", type=Path, help="optionally recheck the scoped proof with Lean 4.30.0")
    args = parser.parse_args()
    try:
        require(__debug__, "Run Python with assertions enabled")
        verdict = run(SCOPE, args.dist, args.lean)
    except (OSError, ValueError, KeyError, TypeError, AssertionError, subprocess.SubprocessError) as error:
        parser.exit(1, f"Candidate evidence rejected. {error}\n")
    print(json.dumps(verdict, indent=2, sort_keys=True))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
