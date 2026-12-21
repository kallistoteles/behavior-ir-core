"""Reproduce the evidence behind the frozen Core release decision."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import copy
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile


REVISION = "e1afdb84847dbae8aa0c303c5550c97733f5be37"
SPEC = "specs/038-core-production-readiness/"
EVIDENCE = "evidence/"
HOST = EVIDENCE + "release-host-review/"
SELECTION = "inputs/performance.json"
REVIEW = EVIDENCE + "release-frozen-review/"
ROOT_TASKS = dict(zip((f"P{i}" for i in range(1, 9)), range(39, 47), strict=True))


def binding(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def require(condition, label):
    if not condition:
        raise ValueError(f"{label} differs from the release evidence")


def git_read(repo, path):
    return subprocess.check_output(["git", "show", f"{REVISION}:{SPEC}{path}"], cwd=repo, timeout=90)


def read_json(repo, path):
    raw = git_read(repo, path)
    return json.loads(raw), binding(raw)


def checked_packet(repo, root, name, release_manifest, source, argv, key):
    stem = f"{EVIDENCE}release-{name}/{name}"
    index, index_pin = read_json(repo, stem + ".json")
    require(index["source"] == source, name + " source")
    require(index["candidate_release_manifest"] == release_manifest, name + " package")
    raw = git_read(repo, stem + ".tar.xz")
    require(index["archive"] == binding(raw), name + " archive")
    work = root / name
    work.mkdir()
    remaining = set(index["files"])
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:xz") as archive:
        for member in archive:
            relative = Path(member.name)
            require(member.isfile() and not relative.is_absolute() and ".." not in relative.parts
                    and member.name in remaining, f"{name} archive member {member.name}")
            data = archive.extractfile(member).read()
            require(binding(data) == index["files"][member.name], name + " manifest")
            target = work / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            remaining.remove(member.name)
    require(not remaining, name + " member list")
    result = subprocess.check_output([sys.executable, "-B", *argv], cwd=work, timeout=180)
    report = json.loads(result)
    require(report == index[key], name + " offline check")
    return index, {"index": index_pin, "archive": index["archive"], "reproduced_stdout": binding(result)}


def counts(p95, names, limit, reported):
    require(set(p95) == set(names) and len(p95) == len(names), "measured trial order and identity")
    values = {name: p95[name] for name in names}
    require(all(type(value) is int and value > 0 for value in values.values()), "retained p95 durations")
    passing = sum(value <= limit for value in values.values())
    require(passing == reported, "p95 pass count")
    return {"p95_ns": values, "passing": passing, "measured": len(names), "highest_p95_ns": max(values.values())}


def host_row(report, subject, endpoint, names, limit):
    require(report["source"] == subject, "host report source")
    require(report["endpoint"] == endpoint, "host report endpoint")
    require(report["latency"]["limit_ns"] == limit, "host report limit")
    require(report["latency"]["measured"] == len(names), "host report count")
    values = dict(zip(names, report["p95_ns"], strict=True))
    result = counts(values, names, limit, report["latency"]["passing"])
    require((result["passing"] == len(names)) == report["latency"]["passed"], "host report verdict")
    require(report["products"] == 3721 and report["resident_restarts"] == 6 and
            report["prefix_restarts"] == 16, "historical original products and recovery")
    return result | {"host_label": report["host_label"], "mount": report["mount"]}


def controls(historical, source, endpoint, names, limit, latest):
    original_copy = copy.deepcopy(historical)
    swapped_source = copy.deepcopy(historical)
    swapped_source["source"] = source
    collapsed = dict(latest["p95_ns"])
    del collapsed[names[-1]]
    candidates = [
        ("passing-predecessor-report", lambda: host_row(original_copy, source, endpoint, names, limit)),
        ("relabeled-predecessor-endpoint", lambda: host_row(swapped_source, source, endpoint, names, limit)),
        ("dropped-repeated-trial", lambda: counts(collapsed, names, limit, latest["passing"])),
        ("reported-pass-despite-measurements",
         lambda: counts(latest["p95_ns"], names, limit, len(names))),
    ]
    rejected = []
    for label, attempt in candidates:
        try:
            attempt()
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError(f"release evidence control passed: {label}")
    return rejected


def review(repo, dist, root):
    freeze, freeze_pin = read_json(repo, SELECTION)
    selected = freeze["selected_release_campaign"]
    source, endpoint = selected["subject"], selected["endpoint"]
    limit = freeze["statistics"]["p95_limit_ns"]
    require(limit == 65_000_000 and freeze["statistics"]["per_cell_acceptance"], "frozen p95 gate")
    require(selected["production_host_qualification"] == "pending", "recorded deployment status")
    names = [f"{i:02d}-{trial['cell']}" for i, trial in enumerate(selected["resident_trials"], 1)
             if trial["latency_acceptance"]]
    require(len(names) == 5, "original measured trial count")
    require([trial["measured"] for trial in selected["resident_trials"] if trial["latency_acceptance"]]
            == [128] * len(names), "original measured operations")
    require([trial["warmup"] for trial in selected["resident_trials"] if trial["latency_acceptance"]]
            == [8] * len(names), "original warmups")

    release_path = selected["release_manifest"]["path"]
    release_raw = git_read(repo, release_path)
    release_manifest = binding(release_raw)
    require(release_manifest == {key: selected["release_manifest"][key] for key in ("bytes", "sha256")},
            "selected release manifest")
    require(release_raw == (dist / "release-manifest.json").read_bytes(), "available release package")
    release = json.loads(release_raw)
    require(release["commit"] == source["commit"], "release package commit")
    for item in release["artifacts"]:
        require(binding((dist / item["file"]).read_bytes())["sha256"] == item["sha256"], item["file"])

    kit, kit_pin = read_json(repo, selected["kit_manifest"]["path"])
    require(kit["source"] == source and kit["endpoint"] == endpoint, "portable kit subject")
    require(kit_pin == {key: selected["kit_manifest"][key] for key in ("bytes", "sha256")},
            "selected kit manifest")
    review_index, review_index_pin = read_json(repo, REVIEW + "index.json")
    earlier, earlier_pin = read_json(repo, REVIEW + "results.json")
    require(review_index["source"] == earlier["source"] == source, "earlier independent review source")
    require(review_index["files"]["results.json"] == earlier_pin, "earlier independent review result")
    require(earlier["release_manifest"] == release_manifest, "earlier independent review package")
    require(earlier["production_acceptance"] == "open", "earlier independent review verdict")

    packets = (
        ("frozen-post-cleanup", ("verify.py", "."), "checks"),
        ("device-receipt-audit", ("replay.py", "cases.json"), "checks"),
        ("execution-coverage", ("verify_published.py", "."), "summary"),
        ("replay-during-migration", ("verify.py", "."), "summary"),
        ("migration-admission", ("verify.py", "."), "summary"),
    )
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = dict(zip(
            (name for name, _, _ in packets),
            pool.map(lambda row: checked_packet(repo, root, row[0], release_manifest,
                                                source, row[1], row[2]), packets),
            strict=True,
        ))

    resident, _ = results["frozen-post-cleanup"]
    require(resident["endpoint"] == endpoint and resident["performance_selection"] == freeze_pin,
            "guest input and endpoint")
    data = resident["checks"]
    require(data["source"] == source and data["exact_products"] == 3721
            and data["exact_original_observations"] == 682 and data["resident_restarts"] == 6
            and data["lifecycle_prefix_restarts"] == 16, "corrected original products and recovery")
    corrected_runs = []
    for label, run in [*data["previous_guest_runs"].items(), ("latest-data-volume", data["new_run"])]:
        row = counts(run["p95_ns"], names, limit, run["passing"])
        corrected_runs.append(row | {"run": label, "host_label": run["host_label"], "mount": run["mount"]})
    require(sum(run["passing"] == len(names) for run in corrected_runs) == 0,
            "present recorded corrected guest pass count")
    cell_status = {
        name: {"passed": sum(row["p95_ns"][name] <= limit for row in corrected_runs),
               "fastest_p95_ns": min(row["p95_ns"][name] for row in corrected_runs),
               "slowest_p95_ns": max(row["p95_ns"][name] for row in corrected_runs)}
        for name in names
    }

    history, history_pin = read_json(repo, EVIDENCE + "release-cold-host-runtime/cold-runtime-check.json")
    predecessor = history["candidate"]
    predecessor_source = {key: predecessor[key] for key in ("commit", "tree")}
    require(predecessor_source != source and predecessor["endpoint"] != endpoint, "prior kit identity")
    earlier_guests = []
    for name in ("guest-host-review", "packaged-host-review"):
        report, pin = read_json(repo, HOST + name + ".json")
        row = host_row(report, predecessor_source, predecessor["endpoint"], names, limit)
        earlier_guests.append(row | {"run": name, "input": pin})
    require(all(run["passing"] == len(names) for run in earlier_guests), "earlier guest pass records")

    tasks = git_read(repo, "tasks.md")
    task_states = {}
    for root_name, number in ROOT_TASKS.items():
        match = re.search(rb"^- \[([ x])\] T" + f"{number:03d}".encode() + rb" ", tasks, re.M)
        require(match is not None, root_name + " task")
        task_states[root_name] = {"task": f"T{number:03d}", "status": "closed" if match[1] == b"x" else "open"}
    require(all(row["status"] == "open" for row in task_states.values()), "recorded root statuses")

    device, _ = results["device-receipt-audit"]
    archived_cases = sum(sum(routes.values()) for routes in device["checks"]["routes"].values())
    require(archived_cases == earlier["packets"]["device-receipt-audit"]["archived_recovery_cases"],
            "archived interruption inventory")
    return {"evidence_revision": REVISION, "source": source, "endpoint": endpoint,
            "input_bindings": {"performance": freeze_pin, "release_manifest": release_manifest,
                               "kit_manifest": kit_pin, "independent_review_index": review_index_pin,
                               "independent_review_result": earlier_pin, "predecessor_kit_review": history_pin,
                               "task_ledger": binding(tasks)},
            "latency": {"limit_ns": limit, "trial_order": names, "corrected_guest_runs": corrected_runs,
                        "corrected_guest_pass_counts_by_trial": cell_status,
                        "predecessor_source": predecessor_source, "predecessor_endpoint": predecessor["endpoint"],
                        "predecessor_guest_passes": earlier_guests},
            "exact_original_products": data["exact_products"],
            "exact_complete_observations": data["exact_original_observations"],
            "resident_restarts": data["resident_restarts"],
            "lifecycle_restarts": data["lifecycle_prefix_restarts"],
            "actual_source_roots": task_states, "archived_interruption_cases": archived_cases,
            "structural_checks": {name: idx["summary"] for name, (idx, _) in results.items() if "summary" in idx},
            "offline_packet_reproductions": {name: pins for name, (_, pins) in results.items()},
            "comparison_controls_rejected": controls(report, source, endpoint, names, limit, corrected_runs[-1]),
            "production_host_qualification": selected["production_host_qualification"],
            "physical_interruption_qualification": "open",
            "independent_end_to_end_acceptance": earlier["production_acceptance"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=lambda s: Path(s).resolve(strict=True), required=True)
    parser.add_argument("--dist", type=lambda s: Path(s).resolve(strict=True), required=True)
    options = parser.parse_args()
    require(__debug__, "Python assertions")
    with tempfile.TemporaryDirectory(prefix="core038-release-decision-") as directory:
        result = review(options.repo, options.dist, Path(directory))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
