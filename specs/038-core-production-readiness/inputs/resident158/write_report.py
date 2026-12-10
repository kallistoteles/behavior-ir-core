"""Publish the paired and reversed-order results while keeping their scopes explicit."""

import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).absolute().parent
ROOT_REPORT = "status-158-owned-governance.md"
STAGE157 = "https://github.com/kallistoteles/behavior-ir-core/actions/runs/48432895922"


def load(name):
    return json.loads((ROOT / name).read_bytes())


def ms(ns):
    return f"{ns / 1e6:.2f}"


def evidence_row(label, row):
    control, candidate = (row["measurements"][arm] for arm in ("control", "candidate"))
    def times(arm):
        return f"{ms(arm['p50_ns'])}/{ms(arm['p95_ns'])}"
    def phase(arm, name):
        return ms(arm["phase_p50"][name]["p50_ns"])
    return (f"| {label} | {times(control)} | {times(candidate)} | "
            f"{phase(control, 'candidate_total')} → {phase(candidate, 'candidate_total')} | "
            f"{phase(control, 'candidate_budget')} → {phase(candidate, 'candidate_budget')} |")


def main():
    base, hosted = json.loads(sys.argv[1])
    raw = base["content"].encode()
    assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == base["sha"]
    first = load("independent.json")
    repeat = load("independent-confirm.json")
    assert first["retained_files_per_release"] == 1526 and repeat["retained_files_per_release"] == 812
    for result in (first, repeat):
        assert result["all_eight_original_observations"] and result["exact_fresh_process_recovery_no_append"]
        assert not result["production_acceptance"]
    _, short, long = first["cases"]
    [long_repeat] = repeat["cases"]
    assert [short["key"], long["key"], long_repeat["key"]] == ["n256-h8", "n256-h128", "n256-h128"]
    def medians(row):
        baseline, candidate = [ms(row["measurements"][arm]["p50_ns"]) for arm in ("control", "candidate")]
        return f"{baseline} to {candidate} ms"
    result = (f"Moving strict content into its governance claim lowered the candidate-work median in all "
              f"three large pairs. The full-transition median went from {medians(short)} at eight starting steps. "
              f"At 128 starting steps it went from {medians(long)} in the first pair and from "
              f"{medians(long_repeat)} in the reversed pair. Both releases matched the same 1,526 retained "
              f"files and the correct fresh-process restart response. The repeat matched the same 812 files "
              f"for the 128-step workload. These are isolated tmpfs measurements.")
    table = "\n".join([
        "| Starting history | Control p50/p95 (ms) | Candidate p50/p95 (ms) | Candidate work p50 (ms) | Budget check p50 (ms) |",
        "| --- | ---: | ---: | ---: | ---: |",
        evidence_row("8 steps, control first", short),
        evidence_row("128 steps, candidate first", long),
        evidence_row("128 steps, control first", long_repeat),
    ])
    before = ("Stage 157's separate consumer passed 143 cases, and its repository gate "
              + ("passed all 13 checks." if hosted["stage157"]["gates_completed_success"]
                 else "remains in progress at publication."))
    if hosted["stage158"].get("run_id"):
        new = "The Stage 158 source is on draft PR #41."
        run_link = (f" · [Stage 158 CI](https://github.com/kallistoteles/behavior-ir-core/actions/runs/"
                    f"{hosted['stage158']['run_id']})")
    else:
        new = ("The exact Stage 158 commit was prepared for the draft, with the current draft head recorded "
               "in the hosted receipt.")
        run_link = ""
    status = (f"{before} {new} [Stage 157 CI]({STAGE157}){run_link} · "
              "[Source commit](evidence/resident158/source-commit.json) · [Hosted binding](evidence/resident158/hosted-status.json)")
    scope = ("All three large candidate medians exceed the 50 ms target on tmpfs. The prescribed ext4 qualification, "
             "whole-source correspondence and complete lifecycle matrix remain open. The production-readiness "
             "ledger remains at **15 of 52 tasks complete**. [Readiness ledger](readiness.md)")
    template = (ROOT / "status-template.md").read_text()
    for token, value in (("RESULT", result), ("TABLE", table), ("HOSTED", status), ("SCOPE", scope)):
        placeholder = "\n" + token + "\n"
        assert template.count(placeholder) == 1
        template = template.replace(placeholder, "\n" + value + "\n")
    template = template.replace("[Independent recheck](evidence/resident158/independent.json)",
                                "[Independent recheck](evidence/resident158/independent.json) · "
                                "[Repeat profile](inputs/resident158/confirm-profile.json) · "
                                "[Repeat receipt](evidence/resident158/confirm-report.json.gz) · "
                                "[Repeat recheck](evidence/resident158/independent-confirm.json)")
    (ROOT / ROOT_REPORT).write_text(template)
    (ROOT / "hosted-status.json").write_text(json.dumps(hosted, indent=2) + "\n")

    readiness = base["content"]
    if hosted["stage157"]["gates_completed_success"]:
        old = "The current native source inventory is refreshed and the successor hosted gate is underway."
        assert readiness.count(old) == 1
        readiness = readiness.replace(old, "The current native source inventory is refreshed and the hosted repository and consumer gates passed.")
    boundary = "## Current requirement matrix"
    assert readiness.count(boundary) == 1
    brief = (f"Stage 158 moves exact shallow candidate content into the governance claim and preserves the original "
             f"memo key for strict-codec fallback. The full-transition medians changed from {medians(short)} "
             f"at eight starting steps, from {medians(long)} in the first 128-step pair and from "
             f"{medians(long_repeat)} in the reversed pair. Exact original observations and fresh recovery "
             f"matched throughout. All three large candidate medians remain above 50 ms on isolated tmpfs. "
             f"[Owned governance candidate]({ROOT_REPORT})")
    readiness = readiness.replace(boundary, brief + "\n\n" + boundary)
    (ROOT / "readiness.md").write_text(readiness)


if __name__ == "__main__":
    main()
