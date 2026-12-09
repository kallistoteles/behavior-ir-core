"""Recompute the frozen diagnostic's resident budget from named archival receipts."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path

PHASES = ("decode_ns", "prepare_ns", "commit_with_recovery_ns", "delivery_ns")
CAPS_MS = (None, 30, 25, 20, 15, 10, 5, 0)
TARGETS = {50: 50_000_000, 95: 100_000_000}
CASES = {"n2-h8", "n2-h128", "n256-h8", "n256-h128"}

def read(path, gz=False):
    opener = gzip.open if gz else open
    with opener(path, "rb") as stream:
        raw = stream.read(1024 * 1024 + 1)
    assert len(raw) <= 1024 * 1024, path
    return json.loads(raw), {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}

def quantile(values, p):
    values = sorted(values)
    return values[(len(values) * p + 99) // 100 - 1]

def distribution(values):
    return {p: quantile(values, p) for p in TARGETS}

def cap_frontier(rows, prepare_cap_ms, p, bound):
    prepare_cap = None if prepare_cap_ms is None else prepare_cap_ms * 1_000_000
    spans = []
    for row in rows:
        prepare = row["prepare_ns"]
        commit = row["commit_with_recovery_ns"]
        other = row["complete_ns"] - prepare - commit
        spans.append((other + (prepare if prepare_cap is None else min(prepare, prepare_cap)), commit))

    def capped(commit_cap):
        return quantile([retained + min(commit_cap, commit) for retained, commit in spans], p)

    maximum = max(commit for _, commit in spans)
    if capped(maximum) <= bound:
        return {"status": "uncapped_commit_fits"}
    if capped(0) > bound:
        return {"status": "target_missed_even_without_commit"}
    lo, hi = 0, maximum
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if capped(mid) <= bound:
            lo = mid
        else:
            hi = mid
    assert capped(lo) <= bound < capped(lo + 1)
    return {"status": "commit_cap_required", "max_commit_cap_ns": lo}

def inspect(archive, frozen):
    index, index_ref = read(archive / "matrix.json.gz", gz=True)
    spec, spec_ref = read(frozen)
    assert index_ref["sha256"] == "c34292198a53b0809a7fece5755266699d9e21f35fc8f121527d56868fc17b72"
    assert index["format"] == "core038.endpoint145-ext4-diagnostic-matrix.v1"
    assert index["binary"]["sha256"] == "022bcca3c9e25eed2803750af6e6dc6395bfd6de9d8ed2795c29e5176e9383ef"
    assert all(index["workload"][k] == v for k, v in spec_ref.items())
    assert spec["statistics"]["p50_limit_ns"] == TARGETS[50] and spec["statistics"]["p95_limit_ns"] == TARGETS[95]
    assert set(row["case"] for row in index["cells"]) == CASES and len(index["cells"]) == 4
    assert len(index["commands"]) == 8
    assert all(x["exit_code"] == 0 and x["group_empty"] and x["stop_reason"] is None
               for x in index["commands"].values())
    output = {"format": "core038.endpoint151-resident-budget.v1", "matrix": index_ref,
              "workload": spec_ref, "targets_ns": TARGETS,
              "scope": "arithmetic on archived measured intervals; no latency predictions or new endpoint execution",
              "passes_frozen_latency": True, "cells": []}
    configurations = {x["id"]: x for x in spec["cells"]}
    for cell in index["cells"]:
        case = cell["case"]
        timing, ref = read(archive / case / "timing.json.gz", gz=True)
        assert all(cell["raw_timing"][k] == v for k, v in ref.items())
        config = configurations[case]
        all_samples = timing["all_samples"]
        samples = timing["samples"]
        assert samples == all_samples[config["warmup"]:] and len(samples) == config["samples"] == 128
        assert timing["population"] == config["population"] and timing["initial_history"] == config["history"]
        assert config["warmup"] == timing["warmup"] == 8
        assert timing["full_original_eight_observations"] and cell["no_append"]
        for i, row in enumerate(all_samples):
            action = spec["resident_sequence"]["actions"][i % 2]
            assert row["action"] == action and row["index"] == i
            assert row["position"] == config["history"] + i + 1
            assert row["exact_reply_history_record_support"] and row["affected_entities"] == 1
            assert all(row[field] >= 0 for field in PHASES)
            assert sum(row[field] for field in PHASES) <= row["complete_ns"]
            assert row["complete_ns"] + row["audit_ns"] == row["product_plus_audit_ns"]
        complete = distribution([row["complete_ns"] for row in samples])
        assert complete == {50: cell["p50_ns"], 95: cell["p95_ns"]}
        misses = [p for p, limit in TARGETS.items() if complete[p] > limit]
        if misses:
            output["passes_frozen_latency"] = False
        amort = []
        for n, observed in zip(spec["lifecycle"]["operation_counts"], timing["amortization"], strict=True):
            first = all_samples[:n]
            product = sum(row["complete_ns"] for row in first)
            audit = sum(row["audit_ns"] for row in first)
            establish = timing["establishment_ns"]
            assert observed == {"operations": n, "establishment_plus_native_operations_ns": establish + product,
                                "including_audits_ns": establish + product + audit}
            amort.append({"operations": n, "establish_plus_operations_ns": establish + product,
                          "operations_ns": product, "audit_ns": audit})
        output["cells"].append({
            "case": case, "timing": ref, "sample_count": len(samples),
            "complete_ns": complete, "missed_percentiles": misses,
            "zero_single_phase_ns": {
                k: distribution([row["complete_ns"]-row[k] for row in samples]) for k in PHASES
            },
            "ideal_prepare_commit_cap_frontier": [{
                 "prepare_cap_ms": cap, "commit_cap_ns": {
                     p: cap_frontier(samples, cap, p, limit) for p, limit in TARGETS.items()
                 },
            } for cap in CAPS_MS],
            "establishment_ns": establish, "history_acquisition_ns": timing["history_acquisition_ns"],
            "fresh_contiguous_observed_prefixes_including_warmup": amort,
        })
    return output

def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("frozen", type=Path)
    parser.add_argument("--require-target", action="store_true")
    args = parser.parse_args()
    evidence = inspect(args.archive, args.frozen)
    print(json.dumps(evidence, indent=2))
    if args.require_target and not evidence["passes_frozen_latency"]:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
