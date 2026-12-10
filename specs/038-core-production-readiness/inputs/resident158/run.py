"""Pair exact resident and restart products against the retained original files."""

import os
import sys

from change import ENDPOINT, PRIOR, ROOT

sys.path.insert(0, str(ENDPOINT))
import build_pair as staged
import run_pair as paired


def main(profile_name="profile.json", run_name="runs"):
    profile = staged.json_at(ROOT / profile_name)
    candidate = staged.json_at(ROOT / "build.json")
    control = staged.json_at(PRIOR / "build.json")
    assert candidate["base_commit"] == profile["base_commit"]
    assert candidate["base_tree"] == profile["base_tree"]
    assert candidate["unchanged_core_binary"] == control["artifacts"]["behavior_core"]["sha256"]
    artifacts = {arm: build["artifacts"]["candidate_endpoint079"]
                 for arm, build in (("control", control), ("candidate", candidate))}
    assert artifacts["control"]["sha256"] != artifacts["candidate"]["sha256"]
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
    result = {
        "format": "core038.resident158-owned-governance-result.v1",
        "profile": staged.file_ref(ROOT / profile_name),
        "candidate_build": staged.file_ref(ROOT / "build.json"),
        "control_build": staged.file_ref(PRIOR / "build.json"),
        "status": "running", "production_acceptance": False, "cells": [],
    }
    staged.write(status, result)
    try:
        for key, *order in profile["pair_order"]:
            original_cell = original[key]
            config = original_cell["config"]
            archive = ENDPOINT / "runs" / (key + ".products.json")
            assert staged.file_ref(archive) == original_cell["exact_manifest"]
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
                rows = staged.json_at(directory / "resident-trace.json")
                assert len(rows) == len(raw["all_samples"])
                rows = rows[config[2]:]
                phases = {name: {
                    "p50_calls": paired.quantile([{"value": row[name][0]} for row in rows], "value", 50),
                    "p50_ns": paired.quantile([{"value": row[name][1]} for row in rows], "value", 50),
                } for name in ("candidate_compute", "candidate_budget", "candidate_memo", "candidate_total",
                               "bundle", "prepare", "commit_recovery")}
                runs[arm] = {"timing": times, "phases": phases, "trace": trace,
                             "execution": execution, "restart": restart}
            result["cells"].append({"key": key, "config": config, "order": order,
                                    "exact_archived_files": len(expected), "archive": staged.file_ref(archive),
                                    "arms": runs})
            staged.write(status, result)
            print(key, {arm: (row["timing"]["p50_ns"], row["timing"]["p95_ns"])
                        for arm, row in runs.items()}, flush=True)
        result["status"] = "passed_diagnostic"
    except BaseException as error:
        result["status"] = "incomplete"
        result["error"] = f"{type(error).__name__}: {error}"
        raise
    finally:
        staged.write(status, result)
        print(result["status"], flush=True)


if __name__ == "__main__":
    main()
