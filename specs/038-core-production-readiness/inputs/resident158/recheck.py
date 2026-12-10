"""Reproduce the paired summaries and check exact observation and restart identity."""

from hashlib import sha256
import json
from math import ceil
from pathlib import Path

ROOT = Path(__file__).absolute().parent


def read(path):
    raw = path.read_bytes()
    return json.loads(raw), {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def quantile(values, p):
    return sorted(values)[ceil(len(values) * p / 100) - 1]


def main(run_name="runs", expected_files=1526, expected_cases=3, output="independent.json"):
    result, binding = read(ROOT / run_name / "report.json")
    assert result["status"] == "passed_diagnostic" and not result["production_acceptance"]
    cases = []
    retained = 0
    for cell in result["cells"]:
        key = cell["key"]
        warmups, samples = cell["config"][2:]
        comparisons, readings = {}, {}
        for arm in cell["order"]:
            raw = ROOT / run_name / arm / key
            ops, ops_ref = read(raw / "result.json")
            trace, trace_ref = read(raw / "resident-trace.json")
            restart, restart_ref = read(raw / "restart-result.json")
            receipt = cell["arms"][arm]
            assert receipt["timing"]["raw_timing"] == ops_ref and receipt["timing"]["raw_restart"] == restart_ref
            assert receipt["trace"] == trace_ref and len(trace) == warmups + samples
            assert restart["exact_original_response"] and restart["no_append"]
            original = [(row["all_eight_sha256"], row["history"], row["response_sha256"], row["affected_entities"])
                        for row in ops["all_samples"]]
            comparisons[arm] = (original, restart["history"], restart["response_sha256"])
            assert len(ops["samples"]) == samples and ops["samples"] == ops["all_samples"][warmups:]
            taken = [row["complete_ns"] for row in ops["samples"]]
            times = {f"p{p}_ns": quantile(taken, p) for p in (50, 95)}
            assert all(receipt["timing"][name] == value for name, value in times.items())
            phases = {}
            for name, recorded in receipt["phases"].items():
                values = {"p50_calls": quantile([r[name][0] for r in trace[warmups:]], 50),
                          "p50_ns": quantile([r[name][1] for r in trace[warmups:]], 50)}
                assert recorded == values
                phases[name] = values
            counts = {name: phases[name]["p50_calls"] for name in
                      ("candidate_compute", "candidate_budget", "candidate_memo", "candidate_total")}
            if samples == 128:
                assert counts == {"candidate_compute": 1, "candidate_budget": 1,
                                  "candidate_memo": 4, "candidate_total": 4}
            readings[arm] = {**times, "restart_ns": restart["native_ns"], "phase_p50": phases}
        assert comparisons["control"] == comparisons["candidate"]
        retained += cell["exact_archived_files"]
        cases.append({
            "key": key, "samples_per_arm": samples, "exact_archived_files": cell["exact_archived_files"],
            "measurements": readings, "median_saved_ns": readings["control"]["p50_ns"] - readings["candidate"]["p50_ns"],
        })
    assert retained == expected_files and len(cases) == expected_cases
    summary = {"format": "core038.resident158-pair-recheck.v1", "source_report": binding,
               "retained_files_per_release": retained, "all_eight_original_observations": True,
               "exact_fresh_process_recovery_no_append": True, "production_acceptance": False, "cases": cases}
    (ROOT / output).write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({row["key"]: row["median_saved_ns"] for row in cases}))


if __name__ == "__main__":
    main()
