"""Reproduce the additional acceptance evidence for the frozen Core candidate."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor

REVISION = "93e69d8a1d5b80799a4a5ae8f8e9f8a26f361c8f"
SOURCE = {
    "commit": "5d4e3c5a577e9419ea7337163afbbe7a9889e3ef",
    "tree": "3071b6b162bee496eb075737a2b9c31be7c64d3d",
}
SPEC = "specs/038-core-production-readiness/"
EVIDENCE = SPEC + "evidence/"
DISTRIBUTION = "evidence/release-archived-uniqueness/release-manifest.json"
PRIOR = "release-current-review/"


def binding(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def checked(condition, context):
    if not condition:
        raise ValueError(f"{context}: reproduction differs from the publication")


def run(argv, cwd, timeout=330):
    result = subprocess.run(argv, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True,
                            timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"{argv[0]} {Path(str(argv[1])).name} exited {result.returncode}\n"
                           f"{(result.stdout + result.stderr).decode(errors='replace')[-2500:]}")
    return result.stdout


def blob(repo, path):
    return run(["git", "show", f"{REVISION}:{path}"], repo, 90)


def unpack(raw, work, files):
    remaining = set(files)
    work.mkdir()
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:xz") as archive:
        for member in archive:
            relative = Path(member.name)
            checked(member.isfile() and not relative.is_absolute() and ".." not in relative.parts
                    and member.name in remaining, f"archive member {member.name}")
            data = archive.extractfile(member).read()
            checked(binding(data) == files[member.name], member.name)
            path = work / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            remaining.remove(member.name)
    checked(not remaining, "archive member list")


def loaded_packet(repo, root, name, release):
    directory = EVIDENCE + f"release-{name}/{name}"
    index_raw = blob(repo, directory + ".json")
    index = json.loads(index_raw)
    checked(index["source"] == SOURCE, name + " source")
    release_pin = index.get("candidate_release_manifest", index.get("release_manifest"))
    checked(release_pin == binding(release), name + " distribution")
    raw = blob(repo, directory + ".tar.xz")
    checked(binding(raw) == index["archive"], name + " archive")
    work = root / name
    unpack(raw, work, index["files"])
    return work, index, {"index": binding(index_raw), "archive": index["archive"]}


def prior_review(repo):
    raw = blob(repo, EVIDENCE + PRIOR + "index.json")
    index = json.loads(raw)
    checked(index["source"] == SOURCE, "prior review source")
    payloads = {name: blob(repo, EVIDENCE + PRIOR + name) for name in index["files"]}
    checked({name: binding(data) for name, data in payloads.items()} == index["files"],
            "prior review files")
    report = json.loads(payloads["results.json"])
    checked(report["source"] == SOURCE and report["evidence_revision"] == index["evidence_revision"],
            "prior verdict inputs")
    checked(report["production_acceptance"] == "open", "prior production verdict")
    return {"index": binding(raw), "checked_files": len(payloads),
            "earlier_evidence_revision": index["evidence_revision"],
            "remaining": report["remaining"]}


def checks(options, root, release):
    old = options.legacy_lean
    lean = options.lean
    specs = [
        ("frozen-language-correspondence", ("reproduce.py", "--lean", old), "reproduction"),
        ("frozen-prefix-replay", ("reproduce.py", "--lean", old), "reproduction"),
        ("frozen-store-correspondence", ("reproduce.py", "--source", options.source), "reproduction"),
        ("frozen-session-admission", ("reproduce.py", "--lean", lean), "checks"),
        ("frozen-restart-correspondence", ("reproduce.py", "--lean", lean), "checks"),
        ("delivery-source-correspondence", ("reproduce.py", ".", "--lean", lean), "checks"),
        ("acceptance-to-delivery", ("reproduce.py", "--lean", lean), "checks"),
        ("support-to-delivery", ("reproduce.py", "--lean", lean), "checks"),
        ("frozen-post-cleanup", ("verify.py", "."), "checks"),
        ("device-receipt-audit", ("replay.py", "cases.json"), "checks"),
        ("frozen-cli-delivery", ("campaign.py", options.source, options.dist), "trials"),
    ]

    def review(spec):
        name, args, expected_key = spec
        work, index, receipt = loaded_packet(options.repo, root, name, release)
        reproduced = run([sys.executable, "-B", *args], work)
        report = json.loads(reproduced)
        if expected_key == "trials":
            checked(reproduced == (work / "results.json").read_bytes(), name + " CLI result bytes")
            observed = {
                "partial_stdout": sum(len(case["limits"]) for case in report["partial_output"].values()),
                "complete_at_size_limit": len(report["partial_output"]),
                "closed_pipes_after_host_artifact": sum(
                    len(case["trials"]) for case in report["published_before_delivery"].values()),
                "healthy_retries": len(report["partial_output"]) + sum(
                    len(case["trials"]) for case in report["published_before_delivery"].values()),
            }
        elif "kernel" in index and "control" in index:
            observed = report["checks"]
            checked(report["kernel"] == index["kernel"] and report["expected_type"] == index["expected_type"]
                    and report["control"] == index["control"] and report["wrong_proof_rejected"],
                    name + " proof and changed-source control")
        elif "kernel" in index:
            observed = report["checks"]
            checked(report["kernel"] == index["kernel"] and report["expected_type"] == index["expected_type"]
                    and report["wrong_proof_rejected"], name + " proof and changed-source control")
        else:
            observed = report
        checked(observed == index[expected_key], name + " results")
        receipt["reproduced_stdout"] = binding(reproduced)
        if name == "frozen-post-cleanup":
            receipt["guest_p95_ns"] = report["new_run"]["p95_ns"]
            receipt["guest_passing"] = report["new_run"]["passing"]
            receipt["exact_products"] = report["exact_products"]
        elif name == "device-receipt-audit":
            receipt["archived_recovery_cases"] = sum(sum(row.values()) for row in report["routes"].values())
            receipt["rejected_controls"] = len(report["controls"])
        elif expected_key == "trials":
            receipt["trials"] = observed
        print(name + " reproduced", file=sys.stderr, flush=True)
        return name, receipt

    with ThreadPoolExecutor(max_workers=2) as workers:
        return dict(workers.map(review, specs))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("repo", "source", "dist", "lean", "legacy-lean"):
        parser.add_argument("--" + name, type=lambda s: Path(s).resolve(strict=True), required=True)
    opt = parser.parse_args()
    checked(__debug__, "Python assertions")
    source = run(["git", "rev-parse", "HEAD", "HEAD^{tree}"], opt.source).decode().splitlines()
    checked(source == [SOURCE["commit"], SOURCE["tree"]], "candidate checkout")
    checked(not run(["git", "status", "--porcelain", "--untracked-files=no"], opt.source),
            "tracked candidate worktree")
    release = blob(opt.repo, SPEC + DISTRIBUTION)
    checked(release == (opt.dist / "release-manifest.json").read_bytes(), "candidate manifest")
    manifest = json.loads(release)
    checked(manifest["commit"] == SOURCE["commit"], "candidate manifest commit")
    for artifact in manifest["artifacts"]:
        checked(binding((opt.dist / artifact["file"]).read_bytes())["sha256"] == artifact["sha256"],
                artifact["file"])
    earlier = prior_review(opt.repo)
    with tempfile.TemporaryDirectory(prefix="core038-frozen-review-") as directory:
        packets = checks(opt, Path(directory), release)
    print(json.dumps({"evidence_revision": REVISION, "source": SOURCE, "release_manifest": binding(release),
                      "prior_review": earlier, "packets": packets, "production_acceptance": "open"},
                     sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
