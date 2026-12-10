"""Reproduce the observed exact comparisons and median/tail summaries."""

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


def main(run_name="runs", expected_files=1526, expected_cases=3, output="independent.json",
         expected_status="passed_diagnostic"):
    result, binding = read(ROOT / run_name / "report.json")
    assert result["status"] == expected_status and not result["production_acceptance"]
    cases = []
    retained = 0
    for cell in result["cells"]:
        key = cell["key"]
        warmups, samples = cell["config"][2:]
        comparisons, readings = {}, {}
        wire = cell["arms"]["candidate"]["wire_counts"]
        assert cell["arms"]["control"]["wire_counts"] == wire
        assert len(wire) == warmups + samples and all(calls > 0 and 0 <= renders <= calls for calls, renders in wire)
        budget = {}
        for arm in cell["order"]:
            raw = ROOT / run_name / arm / key
            ops, ops_ref = read(raw / "result.json")
            trace, trace_ref = read(raw / "resident-trace.json")
            restart, restart_ref = read(raw / "restart-result.json")
            receipt = cell["arms"][arm]
            counts = [[row["candidate_budget"][0], row.get("candidate_budget_fast", [0])[0]]
                      for row in trace]
            assert receipt["budget_counts"] == counts and all(0 <= fast <= total for total, fast in counts)
            budget[arm] = {"calls": sum(total for total, _ in counts), "from_hash_length": sum(fast for _, fast in counts)}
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
            readings[arm] = {**times, "restart_ns": restart["native_ns"], "phase_p50": phases}
        assert comparisons["control"] == comparisons["candidate"]
        retained += cell["exact_archived_files"]
        cases.append({
            "key": key, "samples_per_arm": samples, "exact_archived_files": cell["exact_archived_files"],
            "measurements": readings, "median_saved_ns": readings["control"]["p50_ns"] - readings["candidate"]["p50_ns"],
            "memo_calls_per_measured_op": sorted({calls for calls, _ in wire[warmups:]}),
            "memo_renders_including_warmup": sum(renders for _, renders in wire),
            "budget_calls_including_warmup": budget,
        })
    assert retained == expected_files and len(cases) == expected_cases
    summary = {"format": "core038.resident160-pair-recheck.v1", "source_report": binding,
               "source_status": result["status"],
               "retained_files_per_release": retained, "all_eight_original_observations": True,
               "exact_fresh_process_recovery_no_append": True, "production_acceptance": False, "cases": cases}
    (ROOT / output).write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({row["key"]: row["median_saved_ns"] for row in cases}))


if __name__ == "__main__":
    main()
