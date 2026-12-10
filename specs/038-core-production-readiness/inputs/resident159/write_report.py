"""Publish the Stage 159 observations alongside the retained failed monitor attempt."""

import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).absolute().parent
REPORT = "status-159-exact-module-wire.md"


def load(name):
    return json.loads((ROOT / name).read_bytes())


def ms(ns):
    return f"{ns / 1e6:.2f}"


def transition(row):
    return " to ".join(ms(row["measurements"][arm]["p50_ns"]) for arm in ("control", "candidate")) + " ms"


def evidence_row(history, row):
    control, candidate = [row["measurements"][arm] for arm in ("control", "candidate")]
    counts = ", ".join(map(str, row["memo_calls_per_measured_op"]))
    restart = " → ".join(f"{r['restart_ns'] / 1e9:.2f}" for r in (control, candidate))
    return (f"| {history} | {ms(control['p50_ns'])}/{ms(control['p95_ns'])} | "
            f"{ms(candidate['p50_ns'])}/{ms(candidate['p95_ns'])} | {counts} | "
            f"{row['memo_renders_including_warmup']} | {restart} |")


def main():
    base, hosted = json.loads(sys.argv[1])
    raw = base["content"].encode()
    assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == base["sha"]
    first = load("independent.json")
    retry = load("independent-retry.json")
    catalog = load("coverage-candidate-summary.json")
    assert first["source_status"] == "incomplete" and retry["source_status"] == "passed_diagnostic"
    assert first["retained_files_per_release"] + retry["retained_files_per_release"] == 1526
    for result in (first, retry):
        assert result["all_eight_original_observations"] and result["exact_fresh_process_recovery_no_append"]
        assert not result["production_acceptance"]
    _, short = first["cases"]
    [long] = retry["cases"]
    assert short["key"] == "n256-h8" and long["key"] == "n256-h128"
    calls = sorted({c for row in (short, long) for c in row["memo_calls_per_measured_op"]})
    requests = "seven" if calls == [7] else str(calls)
    rerenders = sum(row["memo_renders_including_warmup"] for row in (short, long))
    render_count = "zero" if rerenders == 0 else str(rerenders)
    result = (f"At 256 objects, the full-transition median moved from {transition(short)} at eight starting steps "
              f"and from {transition(long)} at 128 starting steps. The candidate made {requests} exact wire requests "
              f"per measured operation and performed {render_count} wire renders during the two large sequences, "
              f"including warmups. Both releases matched the same 1,526 retained files and recovered the original "
              f"response after a fresh restart. The pairs ran on isolated tmpfs.")
    table = "\n".join([
        "| Starting history | Control p50/p95 (ms) | Candidate p50/p95 (ms) | Wire requests per operation | Actual renders, including warmup | Fresh recovery (s) |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
        evidence_row("8 steps", short),
        evidence_row("128 steps", long),
    ])
    before_link = "https://github.com/kallistoteles/behavior-ir-core/actions/runs/48436325249"
    prior = hosted["stage158"]
    if prior["gates_completed_success"]:
        gate = "Stage 158 passed all 13 repository checks and the separate consumer job."
    else:
        [job] = [row for row in prior["jobs"] if row["name"] == "gates"]
        outcome = job["conclusion"] if job["status"] == "completed" else "in progress"
        gate = f"Stage 158's separate consumer passed 143 cases. Its repository gate status is {outcome}."
    if hosted["stage159"].get("run_id"):
        next_status = "The Stage 159 source is on draft PR #41."
        run_link = (f" · [Stage 159 CI](https://github.com/kallistoteles/behavior-ir-core/actions/runs/"
                    f"{hosted['stage159']['run_id']})")
    else:
        next_status = "The Stage 159 source commit is prepared. The draft still points to Stage 158."
        run_link = ""
    final_ci = (f"{gate} {next_status} [Stage 158 CI]({before_link}){run_link} · "
                "[Source commit](evidence/resident159/source-commit.json) · [Hosted binding](evidence/resident159/hosted-status.json)")
    p50_met = sum(row["measurements"]["candidate"]["p50_ns"] <= 50_000_000 for row in (short, long))
    latency = ("Both large medians remain above the 50 ms target on tmpfs." if p50_met == 0 else
               f"The 50 ms median target is met in {p50_met} of the two large tmpfs workloads.")
    requirement = (f"{latency} "
                   "The prescribed ext4 qualification and whole-source correspondence remain open. "
                   "The production-readiness ledger remains at **15 of 52 tasks complete**. [Readiness ledger](readiness.md)")
    inventory = ("The refreshed syntax inventory binds 180 inputs to the exact candidate, including 71 Rust sources, "
                 "19 schemas and 15 construct families. It passes the inventory omission controls. Per-construct execution "
                 "and correspondence remain open. [Inventory receipt](evidence/resident159/coverage-candidate-summary.json) · "
                 "[Full catalog](evidence/resident159/coverage-candidate.json.gz)")
    monitor = ("The original 128-step attempt stopped in the disk monitor when a directory scan raced with a Journal "
               "stage-file rename. The retry keeps the original binaries, test inputs, operation counts and disk ceiling. "
               "For this one missing-file condition it restarts the whole scan, with at most eight attempts. The original "
               "smoke and 8-step pairs remain as measured. [Initial receipt](evidence/resident159/report.json.gz) · "
               "[Retry profile](inputs/resident159/retry-profile.json) · [Retry receipt](evidence/resident159/retry-report.json.gz) · "
               "[Retry recheck](evidence/resident159/independent-retry.json)")
    assert catalog["source_commit"] == hosted["stage159"]["candidate"]["sha"] and catalog["files_verified"] == 180
    body = (ROOT / "status-template.md").read_text()
    for token, value in (("RESULT", result), ("TABLE", table), ("HOSTED", final_ci + "\n\n" + inventory),
                         ("SCOPE", requirement)):
        placeholder = "\n" + token + "\n"
        assert body.count(placeholder) == 1
        body = body.replace(placeholder, "\n" + value + "\n")
    body = body.replace("\n## Readiness\n", "\n" + monitor + "\n\n## Readiness\n")
    (ROOT / REPORT).write_text(body)
    (ROOT / "hosted-status.json").write_text(json.dumps(hosted, indent=2) + "\n")
    readiness = base["content"]
    matrix = "## Current requirement matrix"
    assert readiness.count(matrix) == 1
    brief = (f"Stage 159 retains the exact rendered program on its admitted module. Paired tmpfs medians changed "
             f"from {transition(short)} with eight starting steps and from {transition(long)} with 128. "
             f"The candidate served {requests} wire requests per measured transition from the retained bytes. "
             f"Native metadata, concurrent first-use and original observation checks pass. The current candidate "
             f"inventory is refreshed. [Exact module rendering]({REPORT})")
    readiness = readiness.replace(matrix, brief + "\n\n" + matrix)
    lines = readiness.splitlines(keepends=True)
    for index, line in enumerate(lines):
        if line.startswith("| FR-001 "):
            lines[index] = line.replace("the exact Stage 157 draft tree", "the exact Stage 159 candidate tree").replace(
                "evidence/resident157/coverage-candidate-summary.json", "evidence/resident159/coverage-candidate-summary.json")
    (ROOT / "readiness.md").write_text("".join(lines))


if __name__ == "__main__":
    main()
