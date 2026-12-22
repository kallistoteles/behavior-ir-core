"""Check the frozen v0.17.0 deployment kit and emit the host profile."""

import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tarfile
import tempfile

ARCHIVE_BYTES = 3_089_736
ARCHIVE_DIGEST = "d96e5f24f37316d6ba97b7184949778e8653eb3d674249af654606a74c7c16be"
SPEC = Path("specs/038-core-production-readiness")


def unpack_staging(archive, scratch):
    with archive.open("rb") as stream:
        raw = stream.read(ARCHIVE_BYTES + 1)
    if len(raw) != ARCHIVE_BYTES or sha256(raw).hexdigest() != ARCHIVE_DIGEST:
        raise ValueError("use the checked v0.17.0 preview deployment archive")
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:xz") as bundle:
        for member in bundle.getmembers():
            path = Path(member.name)
            if not path.is_relative_to(Path("staging") / SPEC):
                continue
            if not member.isfile() or ".." in path.parts:
                raise ValueError(f"unexpected staged member: {path}")
            target = scratch / path
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as output, bundle.extractfile(member) as source:
                shutil.copyfileobj(source, output)
    return scratch / "staging" / SPEC


def capture(reviewer, args, volume):
    command = [
        sys.executable, "-B", reviewer, "capture", volume, "--host-label", args.host_label,
        "--worker-cpu", str(args.worker_cpu), "--controller-cpus", *map(str, args.controller_cpus),
    ]
    completed = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, timeout=20)
    if completed.returncode != 0:
        raise ValueError(completed.stderr.decode(errors="replace").strip())
    return json.loads(completed.stdout)


def smoke(kit, trial, volume, profile, bwrap):
    sys.path.insert(0, str(kit))
    try:
        qualifier = runpy.run_path(str(kit / "qualify.py"))
        measure = qualifier["measure"]
        _, endpoint, _, runtime = qualifier["verify_endpoint"]()
    finally:
        sys.path.pop(0)
    template = measure.load(kit / "profile-template.json")

    def guard():
        for path, name in ((Path("/"), "root"), (volume, "data")):
            minimum = template[f"minimum_{name}_available_bytes"]
            available = measure.free(path)
            if available < minimum:
                raise ValueError(f"{path} has {available:,} available bytes. The frozen run reserves {minimum:,}")
        if measure.storage(trial) > template["maximum_per_cell_bytes"]:
            raise ValueError("smoke output exceeds the frozen per-cell bound")

    guard()
    trial.mkdir(mode=0o700)
    (trial / "work").mkdir(mode=0o700)
    cell = measure.load(kit / "qualify191/freeze.json")["cells"]["smoke"]
    expected = kit / "qualify191/expected/smoke.json"
    if measure.binding(expected) != cell["manifest"]:
        raise ValueError("frozen smoke product manifest differs")
    for verb, arguments in (("run", cell["config"]), ("restart", [])):
        try:
            measure.phase(trial, str(endpoint), verb, arguments, profile["worker_cpu"],
                          guard, dict(template, sandbox_runtime=runtime), bwrap)
        except RuntimeError as error:
            with (trial / f"{verb}.stderr").open("rb") as log:
                detail = log.read(4096).decode(errors="replace").strip()
            raise ValueError(f"{error}. {detail}".rstrip()) from error
    return measure.verify_case(kit, trial, cell["config"], measure.load(expected))


def preflight(args):
    volume = args.volume.resolve(strict=True)
    bwrap = shutil.which("bwrap")
    if bwrap is None:
        raise ValueError("bubblewrap (bwrap) is required")
    with tempfile.TemporaryDirectory(prefix="core-preview-kit-") as directory:
        spec = unpack_staging(args.archive, Path(directory))
        loader = runpy.run_path(str(spec / "inputs/run-performance-campaign.py"))
        kit_files, reviewer = loader["selected_kit"]()
        profile = capture(reviewer, args, volume)
        # Keep kit and diagnostic output in an owned temporary directory
        # on the qualified path so the smoke uses the same backing store.
        with tempfile.TemporaryDirectory(prefix=".core-preview-smoke-", dir=volume) as temporary:
            work = Path(temporary)
            kit = work / "qualification-kit"
            for name, content in kit_files.items():
                target = kit / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
            (kit / "endpoint").chmod(0o700)
            result = smoke(kit, work / "trial", volume, profile, bwrap)
    if result["recoveries_without_append"] != 1:
        raise ValueError("smoke did not recover the original response without append")
    print(f"Smoke compared {result['products']} original products and recovered the original response.",
          file=sys.stderr)
    return profile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path, help="published deployment-preview.tar.xz")
    parser.add_argument("volume", type=Path, help="existing directory on the intended ext4 test volume")
    parser.add_argument("--host-label", required=True)
    parser.add_argument("--worker-cpu", type=int, required=True)
    parser.add_argument("--controller-cpus", type=int, nargs="+", required=True)
    args = parser.parse_args()
    try:
        if not __debug__:
            raise ValueError("run Python with assertions enabled")
        profile = preflight(args)
    except (OSError, ValueError, RuntimeError, AssertionError, subprocess.SubprocessError) as error:
        parser.exit(1, f"preflight rejected: {error}\n")
    print(json.dumps(profile, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
