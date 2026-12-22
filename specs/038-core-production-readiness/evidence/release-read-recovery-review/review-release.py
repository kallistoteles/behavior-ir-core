"""Review the exact Core 0.17.0 candidate and any supplied deployment results."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
SOURCE = {"commit": "955b86227d2c04a648a508381511807786dc9631",
          "tree": "ff8b5e69251ffc5ff1ff109e066347286261b53f"}
ROLES = ("package", "canonical", "qualification", "device")
EXCLUDED = {"parameters.bin", "compression_prover_key.bin", "core.mir",
            "feature-before038.json", "protected-source"}
LIMIT_NS = 65_000_000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def binding(path):
    require(path.is_file() and not path.is_symlink(), f"expected a regular file: {path.name}")
    with path.open("rb") as stream:
        return {"bytes": path.stat().st_size, "sha256": file_digest(stream, "sha256").hexdigest()}


def extract_archive(role, work, item):
    relative = Path(item["path"])
    require(not relative.is_absolute() and ".." not in relative.parts and
            not EXCLUDED.intersection(relative.parts), f"unexpected evidence location for {role}")
    source = HERE.parent / relative
    require(binding(source) == {key: item[key] for key in ("bytes", "sha256")},
            f"{role} archive differs from the recorded candidate evidence")
    destination = work / role
    destination.mkdir()
    with tarfile.open(source, "r:xz") as archive:
        members = archive.getmembers()
        names = {Path(member.name) for member in members}
        require(len(names) == len(members) and
                all(not name.is_absolute() and ".." not in name.parts and
                    not EXCLUDED.intersection(name.parts) for name in names) and
                all(member.isfile() or member.isdir() for member in members),
                f"{role} archive inventory differs")
        for member in members:
            target = destination / member.name
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.extractfile(member) as original, target.open("xb") as extracted:
                    shutil.copyfileobj(original, extracted)
                target.chmod(member.mode & 0o777)
    return destination


def invoke(directory, name, *args, allowed=(0,)):
    command = [sys.executable, "-B", directory / name, *map(str, args)]
    result = subprocess.run(command, cwd=directory, stdin=subprocess.DEVNULL,
                            capture_output=True, text=True, timeout=180)
    if result.returncode not in allowed:
        lines = result.stderr.strip().splitlines()
        raise ValueError(f"{name}: {lines[-1] if lines else f'exit {result.returncode}'}")
    return result


def compare_dist(directory, pins, label):
    require({path.name for path in directory.iterdir()} == set(pins), f"{label} inventory differs")
    for filename, pin in sorted(pins.items()):
        require(binding(directory / filename) == pin, f"{label} differs: {filename}")


def review_deployment(qualification, devices, endpoint, deployment, device_evidence):
    resident, lifecycle, profile = (path.resolve(strict=True) for path in deployment)
    require(not resident.is_relative_to(lifecycle) and not lifecycle.is_relative_to(resident),
            "keep resident and lifecycle results in separate directories")
    reviewed = invoke(qualification, "verify_deployment_run.py", "review", qualification,
                      resident, lifecycle, "--expected-deployment", profile, allowed=(0, 2))
    host = json.loads(reviewed.stdout)
    require(host["source"] == SOURCE and host["endpoint"] == endpoint and
            host["expected_deployment"]["profile"] == binding(profile),
            "host review differs from the selected release and expected profile")
    latency = host["latency"]
    samples = host["p95_ns"]
    require(latency["limit_ns"] == LIMIT_NS and latency["measured"] == len(samples) == 5 and
            latency["passing"] == sum(value <= LIMIT_NS for value in samples) and
            latency["passed"] == (reviewed.returncode == 0) == (latency["passing"] == 5),
            "host review differs from the frozen threshold or schedule")

    device = None
    if device_evidence is not None:
        root = device_evidence.resolve(strict=True)
        require(all(not root.is_relative_to(path) and not path.is_relative_to(root)
                    for path in (resident, lifecycle)),
                "keep device and timing captures in separate directories")
        native = invoke(devices, "review-device-cases.py", root, profile)
        device = json.loads(native.stdout)
        require(device["report"] == binding(root / "device.json"),
                "device review differs from the supplied device report")

    physical = (device is not None and device["scope"] == "physical-interruption" and
                device["case_kinds_complete"] and not device["missing_native_fixtures"])
    return {"host": host, "device": device,
            "ready_for_independent_deployment_review": bool(latency["passed"] and physical)}


def review(options):
    index = load(HERE / "index.json")
    require(index["source"] == SOURCE and set(index["archives"]) == set(ROLES),
            "recorded release review belongs to another candidate")
    # Keep extraction local to the caller's scratch location.
    with tempfile.TemporaryDirectory(prefix="core038-release-review-") as dirname:
        workspace = Path(dirname)
        unpacked = {role: extract_archive(role, workspace, index["archives"][role]) for role in ROLES}
        package, canonical = (unpacked[role] for role in ("package", "canonical"))
        invoke(canonical, "verify-release-check.py", package)
        receipt = load(canonical / "receipt.json")
        pins = receipt["assets_matched_published_preview"]
        require(receipt["source"] == SOURCE and receipt["exit"] == 0,
                "canonical receipt belongs to another candidate")
        compare_dist(package, pins, "published distribution")
        if options.dist is not None:
            compare_dist(options.dist.resolve(strict=True), pins, "supplied distribution")

        kit = unpacked["qualification"]
        endpoint = binding(kit / "endpoint")
        declaration = load(kit / "endpoint.json")
        require({key: declaration[key] for key in SOURCE} == SOURCE and declaration["endpoint"] == endpoint,
                "qualification endpoint belongs to another candidate")
        result = {
            "decision": "hold", "source": SOURCE, "distribution_assets": pins, "endpoint": endpoint,
            "supplied_distribution_matches": True if options.dist is not None else None,
            "canonical": {"quality_gates": receipt["canonical_gates"],
                          "packaging_checks": receipt["packaging_checks"],
                          "workspace_tests": receipt["workspace_tests"],
                          "external_consumer_tests": receipt["external_consumer_tests"]},
            "archive_bindings": index["archives"],
            "open_source_roots": [f"P{index}" for index in range(1, 9)],
            "independent_final_acceptance": "pending",
        }
        if options.deployment is not None:
            result["deployment"] = review_deployment(kit, unpacked["device"], endpoint,
                                                     options.deployment, options.device_evidence)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dist", type=Path, help="compare another copy of the exact distribution")
    parser.add_argument("--deployment", nargs=3, type=Path, metavar=("RESIDENT", "LIFECYCLE", "EXPECTED_PROFILE"))
    parser.add_argument("--device-evidence", type=Path)
    try:
        args = parser.parse_args()
    except SystemExit as error:
        return 0 if error.code == 0 else 1
    try:
        require(__debug__, "run Python with assertions enabled")
        require(args.device_evidence is None or args.deployment is not None,
                "--device-evidence requires --deployment")
        result = review(args)
    except (OSError, EOFError, ValueError, KeyError, TypeError, IndexError,
            tarfile.TarError, subprocess.SubprocessError) as error:
        parser.exit(1, f"current release evidence rejected: {error}\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
