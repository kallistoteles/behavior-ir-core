"""Pair exact resident and restart products and count the measured budget paths."""

import json
import os
import sys

from change import ENDPOINT, PRIOR, ROOT
from monitor import scan_owned_bytes

sys.path.insert(0, str(ENDPOINT))
import build_pair as staged
import run_pair as paired


def main(profile_name="profile.json", run_name="runs"):
    profile = staged.json_at(ROOT / profile_name)
    candidate = staged.json_at(ROOT / "build.json")
    control = staged.json_at(PRIOR / "build.json")
    assert candidate["base_commit"] == profile["base_commit"]
    assert candidate["base_tree"] == profile["base_tree"]
    artifacts = {arm: build["artifacts"]["candidate_endpoint079"]
                 for arm, build in (("control", control), ("candidate", candidate))}
    assert artifacts["control"]["sha256"] != artifacts["candidate"]["sha256"]
    original_scan = staged.owned_bytes
    def guarded_scan(path):
        return scan_owned_bytes(original_scan, path)
    staged.owned_bytes = paired.owned_bytes = guarded_scan
    staged.HERE = paired.HERE = ROOT
    paired.OUT = ROOT / run_name
    paired.OUT.mkdir(mode=0o700, exist_ok=True)
    for arm in artifacts:
        (paired.OUT / arm).mkdir(mode=0o700, exist_ok=True)
    free = os.statvfs(ROOT)
    assert free.f_bavail * free.f_frsize >= profile["minimum_initial_tmpfs_bytes"]
    matrix = staged.json_at(ENDPOINT / "runs/result.json")
    assert matrix["status"] == "passed_diagnostic"
    original = {cell["cell"]: cell for cell in (matrix["smoke"], *matrix["cells"])}
    status = paired.OUT / "report.json"
    report = {
        "format": "core038.resident160-governance-wire-result.v1",
        "profile": staged.file_ref(ROOT / profile_name),
        "candidate_build": staged.file_ref(ROOT / "build.json"),
        "control_build": staged.file_ref(PRIOR / "build.json"),
        "status": "running", "production_acceptance": False, "cells": [],
    }
    staged.write(status, report)
    try:
        for key, *order in profile["pair_order"]:
            previous = original[key]
            config = previous["config"]
            archive = ENDPOINT / "runs" / (key + ".products.json")
            assert staged.file_ref(archive) == previous["exact_manifest"]
            expected = staged.json_at(archive)
            runs = {}
            for arm in order:
                execution = paired.execute(profile, arm, artifacts[arm], key, "run", config)
                restart = paired.execute(profile, arm, artifacts[arm], key, "restart", [])
                directory = paired.OUT / arm / key
                stdout = (paired.OUT / f"{key}.{arm}.run.stdout").read_text()
                raw, times = paired.inspect(directory, config, stdout)
                files = paired.products(directory)
                trace = files.pop("resident-trace.json")
                assert files == expected
                assert [line for line in stdout.splitlines() if line.startswith("resident157_reused=")] == [
                    f"resident157_reused={config[2]+config[3]}"
                ]
                wire_lines = [line.partition("=")[2] for line in stdout.splitlines()
                              if line.startswith("resident159_wire=")]
                [encoded] = wire_lines
                wire = json.loads(encoded)
                assert len(wire) == config[2] + config[3]
                assert all(calls > 0 and 0 <= renders <= calls for calls, renders in wire)
                rows = staged.json_at(directory / "resident-trace.json")
                assert len(rows) == len(raw["all_samples"])
                budget_counts = [[row["candidate_budget"][0], row.get("candidate_budget_fast", [0])[0]]
                                 for row in rows]
                if arm == "control":
                    assert not any(fast for _, fast in budget_counts)
                rows = rows[config[2]:]
                phases = {name: {
                    "p50_calls": paired.quantile([{"value": row[name][0]} for row in rows], "value", 50),
                    "p50_ns": paired.quantile([{"value": row[name][1]} for row in rows], "value", 50),
                } for name in ("candidate_compute", "candidate_budget", "candidate_memo", "candidate_total",
                               "bundle", "prepare", "commit_recovery", "snapshot", "provenance_check", "invoke_resolved")}
                runs[arm] = {"timing": times, "phases": phases, "trace": trace, "wire_counts": wire,
                             "budget_counts": budget_counts,
                             "execution": execution, "restart": restart}
            report["cells"].append({"key": key, "config": config, "order": order,
                                    "exact_archived_files": len(expected), "archive": staged.file_ref(archive),
                                    "arms": runs})
            staged.write(status, report)
            print(key, {arm: (row["timing"]["p50_ns"], row["timing"]["p95_ns"])
                        for arm, row in runs.items()}, flush=True)
        report["status"] = "passed_diagnostic"
    except BaseException as error:
        report["status"] = "incomplete"
        report["error"] = f"{type(error).__name__}: {error}"
        raise
    finally:
        staged.write(status, report)
        print(report["status"], flush=True)


if __name__ == "__main__":
    main()
