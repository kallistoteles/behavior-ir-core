import argparse
from itertools import product
import json
from math import comb
from pathlib import Path

parser = argparse.ArgumentParser(description="Check the finite lifecycle campaign coverage totals.")
parser.add_argument("report", type=Path, nargs="?")
args = parser.parse_args()
branches = []
for families in (1, 2):
    states = valid = attempts = 0
    for parents, counts in product(range(3), product(range(3), repeat=families)):
        children = sum(counts)
        all_states = 2 * 2**parents * (2 * parents)**children
        admissible = 2 * sum(
            comb(parents, open_parents) * (parents + open_parents)**children
            for open_parents in range(parents + 1)
        )
        operations = 1 + parents * (3 + families) + 3 * children
        states += all_states
        valid += admissible
        attempts += admissible * operations
    branches.append({
        "child_types": families,
        "core_valid_source_states": states,
        "safety_valid_source_states": valid,
        "attempts": attempts,
    })
counts = {
    key: sum(branch[key] for branch in branches)
    for key in ("core_valid_source_states", "safety_valid_source_states", "attempts")
}
output = {"expected_counts": counts, "by_child_types": branches, "verified_report": False}
if args.report is not None:
    report = json.loads(args.report.read_text())
    assert report["format"] == "behavior.safety_exhaustive_coverage.v1"
    assert report["passed"] is True and report["unsafe_certified_commits"] == 0
    assert {key: report[key] for key in counts} == counts
    assert report["committed"] == sum(report["commits_by_action"].values())
    assert 0 < report["committed"] <= report["attempts"]
    output.update(verified_report=True, committed=report["committed"])
print(json.dumps(output, indent=2, sort_keys=True))
