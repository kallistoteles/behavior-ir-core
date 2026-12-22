"""Review the corrected Core preview and any saved deployment evidence."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile

SOURCE = {
    "commit": "a654a15ee016754f1afd7bb98ba1cdd66a923f5b",
    "tree": "2e757a4734527cc6aaefed97de7172d145b59fc4",
}
PARENT = "57a6f053087b26e554daf79c4617479dbc2022bc"
VERSION = "0.17.0"
CLI = f"behavior-{VERSION}-x86_64-linux-musl"
CORPUS = f"behavior-conformance-{VERSION}.tar.gz"
LIMIT_NS = 65_000_000
ASSETS = {"SHA256SUMS", "release-manifest.json", CLI, CORPUS}
GATES = [
    "cargo fmt", "clippy", "cargo test", "prepared state work",
    "incremental validation work", "cargo build", "determinism check",
    "boundary", "public surface", "external consumer", "workflows", "terms", "script tests",
]
STAGES = ["1 gates", "2 reproducible", "3 version", "4 clean run", "5 conformance"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def binding(path):
    require(path.is_file() and not path.is_symlink(), f"expected a regular file: {path.name}")
    with path.open("rb") as stream:
        return {"bytes": path.stat().st_size, "sha256": file_digest(stream, "sha256").hexdigest()}


def extract(root, work, name, pin):
    path = root / name
    require(binding(path) == pin, f"archive differs: {name}")
    destination = work / name.removesuffix(".tar.xz")
    destination.mkdir()
    with tarfile.open(path, "r:xz") as archive:
        members = archive.getmembers()
        names = {Path(member.name) for member in members}
        require(len(names) == len(members) and all(not name.is_absolute() and ".." not in name.parts for name in names)
                and all(member.isfile() or member.isdir() for member in members),
                f"archive inventory differs: {name}")
        archive.extractall(destination, filter="data")
    return destination


def json_command(directory, script, *arguments, statuses=(0,)):
    command = [sys.executable, "-B", directory / script, *map(str, arguments)]
    result = subprocess.run(command, cwd=directory, capture_output=True, text=True, timeout=180)
    if result.returncode not in statuses:
        detail = result.stderr.strip()
        if detail.startswith("Traceback (most recent call last):"):
            detail = detail.splitlines()[-1].removeprefix("ValueError: ")
        raise ValueError(detail or f"{script} exited {result.returncode}")
    return json.loads(result.stdout), result.returncode


def check_package(directory, pins):
    require(set(pins) == ASSETS and {path.name for path in directory.iterdir()} == ASSETS,
            "distribution asset inventory differs")
    for name in sorted(ASSETS):
        require(binding(directory / name) == pins[name], f"distribution asset differs: {name}")
    want = {name: pins[name]["sha256"] for name in ASSETS - {"SHA256SUMS"}}
    actual = {}
    for line in (directory / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        require(name not in actual, f"duplicate checksum entry: {name}")
        actual[name] = digest
    require(actual == want, "distribution checksum inventory differs")
    manifest = load(directory / "release-manifest.json")
    require(manifest["commit"] == SOURCE["commit"] and manifest["release"] == VERSION
            and manifest["tag"] == f"v{VERSION}" and manifest["versions"]["engine"] == VERSION,
            "distribution release identity differs")
    artifacts = manifest["artifacts"]
    require(len(artifacts) == 2 and {row["file"]: row["sha256"] for row in artifacts}
            == {name: want[name] for name in (CLI, CORPUS)}, "release manifest asset bindings differ")


def check_release_receipts(packet, evidence):
    canonical = (packet / "canonical.log").read_text()
    gate_results = re.findall(r"^gates: (.+)$", canonical, re.MULTILINE)
    require(gate_results == [*GATES, "FAILED script tests"]
            and "rg: command not found" in canonical
            and (packet / "canonical.exit").read_text().strip() == "1",
            "canonical gate attempt receipt differs")
    script = (packet / "script-recheck.log").read_text()
    require("test_digest_subset: OK" in script and "test_resulting_state_determinism: OK" in script
            and "FAILED" not in script and (packet / "script-recheck.exit").read_text().strip() == "0",
            "script gate completion receipt differs")
    package = (packet / "package-check.log").read_text()
    names = re.findall(r"^release-check: step (.+)$", package, re.MULTILINE)
    require(names == STAGES and "release-check: OK (" in package
            and (packet / "package-check.exit").read_text().strip() == "0",
            "package check completion receipt differs")

    def count(log):
        return sum(map(int, re.findall(r"^test result: ok\. (\d+) passed; 0 failed;", log, re.MULTILINE)))

    recorded = evidence["canonical_release_check"]
    require(recorded["quality_gates"] == len(GATES) and recorded["release_stages"] == len(STAGES) and recorded["exit"] == 0
            and recorded["workspace_tests"] == count(canonical.split("gates: prepared state work", 1)[0])
            and recorded["test_executions"] == count(canonical)
            and recorded["separate_consumer_tests"] == count((packet / "separate-consumer-check.log").read_text()),
            "canonical test totals differ")
    require((packet / "candidate-source.txt").read_text().splitlines()
            == [SOURCE["commit"], SOURCE["tree"], PARENT], "release receipt source differs")
    return recorded


def check_smoke(packet, kit, evidence):
    endpoint = load(kit / "endpoint.json")
    pin = binding(kit / "endpoint")
    require({key: endpoint[key] for key in SOURCE} == SOURCE and endpoint["endpoint"] == pin,
            "qualification endpoint identity differs")
    kit_pin = load(packet / "host-kit-binding.json")
    require(kit_pin["source"] == SOURCE and kit_pin["endpoint"] == pin
            and kit_pin["measurements"] == 5 and kit_pin["p95_target_ns"] == LIMIT_NS,
            "qualification kit receipt differs")
    smoke = load(packet / "smoke/smoke-summary.json")
    require(smoke == evidence["host_kit_smoke"] and smoke["source"] == SOURCE
            and smoke["endpoint"] == pin and smoke["guest_only"] and not smoke["timed_production_campaign_run"],
            "smoke scope or subject differs")
    expected = load(kit / "qualify191/expected/smoke.json")
    restart_contract = binding(packet / "smoke/restart-contract.json")
    require(restart_contract == load(kit / "smoke-restart-binding.json")["published_member"],
            "smoke restart contract differs")
    require(load(packet / "smoke/products.json") == expected and smoke["products"] == len(expected)
            and smoke["configuration"] == [2, 8, 0, 2] and smoke["exact_observations"] == 2,
            "smoke observation products differ")
    restart = load(packet / "smoke/restart-result.json")
    contract = load(packet / "smoke/restart-contract.json")
    require(restart["no_append"] and restart["exact_original_response"]
            and restart["history"] == contract["head"]
            and restart["response_sha256"] == contract["response_sha256"]
            and smoke["exact_recovery_without_append"] == 1, "smoke restart result differs")
    return smoke


def deployment(kit, device_kit, endpoint, resident, lifecycle, expected, device):
    roots = [path.resolve(strict=True) for path in (resident, lifecycle)]
    expected = expected.resolve(strict=True)
    require(not roots[0].is_relative_to(roots[1]) and not roots[1].is_relative_to(roots[0]),
            "keep the resident and lifecycle results in separate directories")
    host, status = json_command(kit, "verify_deployment_run.py", "review", kit, *roots,
                                "--expected-deployment", expected, statuses=(0, 2))
    require(host["source"] == SOURCE and host["endpoint"] == endpoint
            and host["expected_deployment"]["profile"] == binding(expected),
            "timing evidence differs from the selected build or profile")
    latency = host["latency"]
    measured = host["p95_ns"]
    require(latency["limit_ns"] == LIMIT_NS and latency["measured"] == len(measured) == 5
            and latency["passing"] == sum(value <= LIMIT_NS for value in measured)
            and latency["passed"] == (status == 0) == (latency["passing"] == 5),
            "timing verdict differs from the frozen threshold or schedule")
    recovery = None
    if device is not None:
        device = device.resolve(strict=True)
        require(all(not device.is_relative_to(path) and not path.is_relative_to(device) for path in roots),
                "keep the timing and device captures in separate directories")
        recovery, _ = json_command(device_kit, "review-device-cases.py", device, expected)
    physical = recovery is not None and recovery["scope"] == "physical-interruption" and recovery["case_kinds_complete"]
    return {"host": host, "device": recovery,
            "ready_for_independent_deployment_review": bool(latency["passed"] and physical),
            "independent_deployment_acceptance": "pending"}


def review(root, dist=None, host=None, device=None):
    evidence = load(root / "manifest.json")
    require(evidence["source"] == SOURCE | {"parent": PARENT} and evidence["production_qualification"] is False,
            "release evidence source or qualification scope differs")
    with tempfile.TemporaryDirectory(prefix="core038-corrected-review-") as work:
        work = Path(work)
        packet = extract(root, work, "legacy-source-relocation.tar.xz", evidence["archive"])
        kit = extract(root, work, "qualification-kit.tar.xz", evidence["qualification_kit"])
        device_kit = extract(root, work, "device-capture-kit.tar.xz", evidence["device_capture_kit"])
        package = extract(root, work, "preview-package.tar.xz", evidence["package_archive"])
        pins = evidence["package_assets"]
        check_package(package, pins)
        require(evidence["packaged_variant"] == pins[CLI]
                and binding(packet / "preview-release-manifest.json") == pins["release-manifest.json"],
                "package receipt binds different release assets")
        if dist is not None:
            check_package(dist, pins)
        gates = check_release_receipts(packet, evidence)
        regression, _ = json_command(packet, "review.py", packet)
        require(regression == load(packet / "review.json") == evidence["scoped_regression"],
                "legacy source relocation regression differs")
        smoke = check_smoke(packet, kit, evidence)
        recovered, _ = json_command(device_kit, "review-device-cases.py",
                                    packet / "device-cases", packet / "device-guest-profile.json")
        require(recovered == load(packet / "device-reviewed.json") and recovered["scope"] == "rehearsal"
                and recovered["case_kinds_complete"] and len(recovered["cases"]) == evidence["device_rehearsal"]["cases"]
                and sum("native_capture" in receipt for receipt in recovered["cases"].values())
                == evidence["device_rehearsal"]["native_receipts"], "device rehearsal differs")
        verdict = {
            "decision": "hold", "source": SOURCE, "canonical_release_check": gates,
            "legacy_regression": regression, "distribution_assets": pins, "guest_smoke": smoke,
            "device_rehearsal": evidence["device_rehearsal"], "open_whole_source_roots": [f"P{i}" for i in range(1, 9)],
            "independent_final_acceptance": "pending",
        }
        if host is not None:
            verdict["deployment_evidence"] = deployment(kit, device_kit, smoke["endpoint"], *host, device)
    return verdict


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, help="compare a separately held distribution")
    parser.add_argument("--deployment", nargs=3, type=Path, metavar=("RESIDENT", "LIFECYCLE", "EXPECTED_PROFILE"))
    parser.add_argument("--device-evidence", type=Path)
    try:
        args = parser.parse_args()
    except SystemExit as usage:
        return 0 if usage.code == 0 else 1
    try:
        require(__debug__, "run Python with assertions enabled")
        require(args.device_evidence is None or args.deployment is not None,
                "--device-evidence requires --deployment")
        verdict = review(Path(__file__).resolve().parent, args.dist, args.deployment, args.device_evidence)
    except (OSError, EOFError, ValueError, KeyError, TypeError, tarfile.TarError, subprocess.SubprocessError) as error:
        parser.exit(1, f"corrected preview evidence rejected: {error}\n")
    print(json.dumps(verdict, indent=2, sort_keys=True))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
