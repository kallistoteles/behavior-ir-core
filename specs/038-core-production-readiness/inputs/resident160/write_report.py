"""Publish the paired Stage 160 diagnostic and exact candidate bindings."""

import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).absolute().parent
REPORT = "status-160-exact-governance-charge.md"
RUN_158 = "https://github.com/kallistoteles/behavior-ir-core/actions/runs/48436325249"


def load(name):
    return json.loads((ROOT / name).read_bytes())


def ms(ns):
    return f"{ns / 1e6:.2f}"


def movement(row):
    return " to ".join(ms(row["measurements"][arm]["p50_ns"]) for arm in ("control", "candidate")) + " ms"


def table_row(history, row):
    left, right = [row["measurements"][arm] for arm in ("control", "candidate")]
    phase = lambda arm, key: arm["phase_p50"][key]["p50_ns"]
    charge = [phase(arm, "candidate_budget") for arm in (left, right)]
    return (f"| {history} | {ms(left['p50_ns'])}/{ms(left['p95_ns'])} | "
            f"{ms(right['p50_ns'])}/{ms(right['p95_ns'])} | "
            f"{ms(phase(left, 'candidate_total'))} → {ms(phase(right, 'candidate_total'))} | "
            f"{charge[0] / 1e3:.1f} → {charge[1] / 1e3:.1f} |")


def main():
    base, hosted = json.loads(sys.argv[1])
    raw = base["content"].encode()
    assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == base["sha"]
    evidence = load("independent.json")
    catalog = load("coverage-candidate-summary.json")
    physical = load("ext4-smoke.json")
    assert evidence["source_status"] == "passed_diagnostic"
    assert evidence["retained_files_per_release"] == 1526 and not evidence["production_acceptance"]
    assert evidence["all_eight_original_observations"] and evidence["exact_fresh_process_recovery_no_append"]
    assert physical["status"] == "passed_diagnostic" and physical["exact_files"] == 22
    assert physical["filesystem"]["type"] == "ext4" and not physical["production_acceptance"]
    _, short, long = evidence["cases"]
    assert [short["key"], long["key"]] == ["n256-h8", "n256-h128"]
    calls = [row["budget_calls_including_warmup"]["candidate"] for row in (short, long)]
    hits = sum(row["from_hash_length"] for row in calls)
    examined = sum(row["calls"] for row in calls)
    result = (f"At 256 objects, the full-transition median moved from {movement(short)} at eight starting steps "
              f"and from {movement(long)} at 128 starting steps. The candidate used the exact hash input length "
              f"for {hits} of {examined} budget checks across the two large sequences, including warmups. "
              "Both releases matched the same 1,526 retained files and recovered the original response after restart. "
              "The workloads ran on isolated tmpfs.")
    table = "\n".join([
        "| Starting history | Control p50/p95 (ms) | Candidate p50/p95 (ms) | Candidate work p50 (ms) | Budget check p50 (µs) |",
        "| --- | ---: | ---: | ---: | ---: |",
        table_row("8 steps", short), table_row("128 steps", long),
    ])
    before = hosted["stage158"]
    if before["gates_completed_success"]:
        gate = "Stage 158 passed all 13 repository checks and the separate consumer job."
    else:
        [job] = [row for row in before["jobs"] if row["name"] == "gates"]
        outcome = job["conclusion"] if job["status"] == "completed" else "in progress"
        gate = f"Stage 158 passed the separate consumer job. Its repository gate status is {outcome}."
    gate_links = f"[Stage 158 CI]({RUN_158})"
    middle = hosted["stage159"]
    if middle.get("run_id"):
        gate += (" Stage 159 passed the same repository and consumer gates."
                 if middle["gates_completed_success"] else " The draft has advanced to Stage 159.")
        gate_links += f" · [Stage 159 CI](https://github.com/kallistoteles/behavior-ir-core/actions/runs/{middle['run_id']})"
    latest = "The Stage 160 source commit is prepared."
    if hosted["stage160"].get("run_id"):
        latest = "The Stage 160 source is on draft PR #41."
        gate_links += f" · [Stage 160 CI](https://github.com/kallistoteles/behavior-ir-core/actions/runs/{hosted['stage160']['run_id']})"
    final_ci = (f"{gate} {latest} {gate_links} · [Source commit](evidence/resident160/source-commit.json) · "
                "[Hosted binding](evidence/resident160/hosted-status.json)")
    p50_met = sum(row["measurements"]["candidate"]["p50_ns"] <= 50_000_000 for row in (short, long))
    latency = {
        0: "Both large medians remain above the 50 ms target on tmpfs.",
        1: "One of the two large tmpfs workloads met the 50 ms median target.",
        2: "Both large tmpfs workloads met the 50 ms median target.",
    }[p50_met]
    requirement = (f"{latency} The prescribed ext4 qualification and whole-source correspondence remain open. "
                   "The production-readiness ledger remains at **15 of 52 tasks complete**. [Readiness ledger](readiness.md)")
    inventory = ("The refreshed syntax inventory binds 180 inputs to the exact candidate, including 71 Rust sources, "
                 "19 schemas and 15 construct families. It passes the inventory omission controls. Per-construct execution "
                 "and correspondence remain open. [Inventory receipt](evidence/resident160/coverage-candidate-summary.json) · "
                 "[Full catalog](evidence/resident160/coverage-candidate.json.gz)")
    physical_table = [
        "| Action | Complete on tmpfs (ms) | Complete on ext4 (ms) | Ext4 commit with recovery (ms) | Ext4 Journal sync spans (ms) |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in physical["observations"]:
        elapsed = row["complete_ns"]
        sync = row["ext4_journal_file_sync"][1] + row["ext4_journal_directory_sync"][1]
        physical_table.append(f"| {row['action']} | {ms(elapsed['tmpfs'])} | {ms(elapsed['ext4'])} | "
                              f"{ms(row['commit_with_recovery_ns']['ext4'])} | {ms(sync)} |")
    diagnostic = ("## Two transitions on the data volume\n\n"
                  "The same Stage 160 binary matched all 22 smoke files on the local ext4 data volume. A fresh process "
                  "recovered the original response without an append. These two sequential observations start from "
                  "eight history steps at 256 objects. They leave the ext4 latency distribution unmeasured.\n\n"
                  + "\n".join(physical_table) + "\n\n"
                  "Preparation took about 14 ms on both filesystems. Most of the extra time was in commit and delivery. "
                  "The trace includes two Journal file syncs and two Journal directory syncs in each ext4 transition. "
                  "[Ext4 profile](inputs/resident160/ext4-profile.json) · [Ext4 receipt](evidence/resident160/ext4-smoke.json) · "
                  "[Raw samples](evidence/resident160/ext4-result.json) · [Trace](evidence/resident160/ext4-resident-trace.json)")
    assert catalog["source_commit"] == hosted["stage160"]["candidate"]["sha"] and catalog["files_verified"] == 180
    body = (ROOT / "status-template.md").read_text()
    for token, value in (("RESULT", result), ("TABLE", table), ("HOSTED", final_ci + "\n\n" + inventory),
                         ("SCOPE", requirement)):
        placeholder = "\n" + token + "\n"
        assert body.count(placeholder) == 1
        body = body.replace(placeholder, "\n" + value + "\n")
    body = body.replace("\n## Readiness\n", "\n" + diagnostic + "\n\n## Readiness\n")
    (ROOT / REPORT).write_text(body)
    (ROOT / "hosted-status.json").write_text(json.dumps(hosted, indent=2) + "\n")
    readiness = base["content"]
    matrix = "## Current requirement matrix"
    assert readiness.count(matrix) == 1
    brief = (f"Stage 160 reuses the exact hash input length for the existing governance memo charge, and passes "
             f"decisions to the same Core validator by reference. Paired tmpfs medians changed from {movement(short)} "
             f"at eight starting steps and from {movement(long)} at 128. Original observations and restart recovery "
             f"match throughout. Two exact ext4 observations took 73.39 and 104.74 ms. The candidate source inventory "
             f"is refreshed. [Governance validation and budget]({REPORT})")
    readiness = readiness.replace(matrix, brief + "\n\n" + matrix)
    lines = readiness.splitlines(keepends=True)
    for index, line in enumerate(lines):
        if line.startswith("| FR-001 "):
            lines[index] = line.replace("the exact Stage 159 candidate tree", "the exact Stage 160 candidate tree").replace(
                "evidence/resident159/coverage-candidate-summary.json", "evidence/resident160/coverage-candidate-summary.json")
    (ROOT / "readiness.md").write_text("".join(lines))


if __name__ == "__main__":
    main()
