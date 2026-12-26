import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path

parser = argparse.ArgumentParser(description="Predict accepted actions from the finite lifecycle model rules.")
parser.add_argument("report", type=Path, nargs="?")
args = parser.parse_args()
counts = Counter()
for family_count in (1, 2):
    for parent_count in range(3):
        for family_sizes in product(range(3), repeat=family_count):
            families = tuple(f for f, n in enumerate(family_sizes) for _ in range(n))
            for parents_open in product((False, True), repeat=parent_count):
                for owners in product(range(parent_count), repeat=len(families)):
                    for active in product((False, True), repeat=len(families)):
                        if any(on and not parents_open[parent] for parent, on in zip(owners, active, strict=True)):
                            continue
                        # Both encodings of the same typed IDs are exercised.
                        id_variants = 2
                        counts["create_parent"] += id_variants
                        for parent, is_open in enumerate(parents_open):
                            counts["reopen"] += id_variants
                            owned_phases = [on for owner, on in zip(owners, active, strict=True) if owner == parent]
                            if not any(owned_phases):
                                counts["stop"] += id_variants
                            if not owned_phases:
                                counts["remove_parent"] += id_variants
                            if is_open:
                                counts["create_child"] += id_variants
                                if family_count == 2:
                                    counts["other_create_child"] += id_variants
                        for family, owner in zip(families, owners, strict=True):
                            prefix = "other_" if family else ""
                            counts[f"{prefix}finish"] += id_variants
                            counts[f"{prefix}remove_child"] += id_variants
                            if parents_open[owner]:
                                counts[f"{prefix}activate"] += id_variants

summary = {"expected_commits_by_action": dict(counts), "expected_committed": counts.total()}
if args.report is not None:
    report = json.loads(args.report.read_text())
    assert report["commits_by_action"] == counts, (report["commits_by_action"], counts)
    assert report["committed"] == counts.total()
    summary["verified_report"] = True
print(json.dumps(summary, indent=2, sort_keys=True))
