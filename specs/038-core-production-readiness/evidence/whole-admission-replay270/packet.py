"""Publish the isolated replay of the exact composed admission input."""

import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).absolute().parent
OUT = ROOT / "publication"
SPEC = "specs/038-core-production-readiness/"
REPORT = "status-270-whole-admission-replay.md"
EVIDENCE = "evidence/whole-admission-replay270"

sys.path.insert(0, str(ROOT.parent / "integrated269"))
import summarize

from replay_whole import replay


def load(name):
    return json.loads((ROOT / name).read_bytes())


def main(parent):
    setup = load("accounted-scope.json")
    result = load("accounted-result.json")
    previous = load("scope.json")
    assert setup["source"] == previous["source"] and setup["input"] == previous["input"]
    assert result["exit"] == 2 and result["stop"] is None and not result["products"]
    assert setup["input"] == replay.digest(ROOT / "whole270.llbc")
    assert setup["compiler"] == replay.digest(ROOT / "translator")
    assert result["usage"] == replay.digest(ROOT / "accounted-usage.txt")
    for channel in ("stdout", "stderr"):
        assert result[channel] == replay.digest(ROOT / ("accounted." + channel))
    summarize.ROOT = ROOT
    observed = summarize.diagnostics(summarize.clean("accounted.stdout"), summarize.clean("accounted.stderr"))
    assert observed["progress"]["Translated transparent functions"] == [438, 606]
    assert len(observed["primary_diagnostics"]) == 71 and observed["terminal_exception"] == ["exception Aeneas.Errors.CFailure(_)"]
    assert not observed["loop_owners"] and not observed["mixed_groups"]
    first = load("result.json")
    assert first["exit"] == 134 and first["usage"] is None
    OUT.mkdir(mode=0o700)
    for name in ("scope.json", "replay_whole.py", "replay_accounted.py", "result.json", "whole270-receipt.json", "whole270.stderr",
                 "accounted-scope.json", "accounted-result.json", "accounted.stdout", "accounted.stderr", "accounted-usage.txt", "packet.py"):
        shutil.copyfile(ROOT / name, OUT / name)
    (OUT / "audit.json").write_text(json.dumps({"scope": setup, "result": result, "diagnostics": observed,
                                                "wrapper_rss_scope": "sandbox launcher"}, indent=2) + "\n")
    report = f"""# Stage 270 — Isolated whole-admission replay

The composed admission tree `{setup['source']['tree']}` was run again using the identical captured input, translator and address, CPU and wall-time bounds. The build jobs had completed before the replay. The translator reached 438 of 606 transparent functions in {result['wall_seconds']:.1f} seconds, compared with 376 in Stage 269. It exits 2 with `CFailure` during function translation, with 71 primary diagnostics and zero emitted Lean files. The earlier exit 137 did not recur. [Replay audit]({EVIDENCE}/audit.json) · [Earlier attempt](status-269-composed-admission.md)

The loop-return and mixed declaration-group failures remain absent. The largest sets of named diagnostics identify expression type checking, declaration resolution, wire admission JSON and hashing. In declaration resolution, ten reported closure failures arise in the chain that reads public names for the 0.8 command profile. An ordered traversal is the next scoped check. [Translator diagnostics]({EVIDENCE}/accounted.stdout)

The first instrumentation attempt failed during launcher startup. The recovered host-side timing records the sandbox launcher's resource usage. Translator peak RSS remains unmeasured, and the original exit 137 has an undetermined cause. [Process accounting]({EVIDENCE}/accounted-usage.txt)
"""
    (OUT / REPORT).write_text(report)
    ledger = subprocess.check_output(["git", "-C", ROOT.parent / "git", "cat-file", "blob",
                                      f"{parent}:{SPEC}readiness.md"], timeout=30).decode()
    marker = "\n## Immediate implementation boundary\n"
    assert ledger.count(marker) == 1
    note = ("Stage 270 repeats the exact composed admission input in isolation and records the later function-translation "
            f"failure and its owner groups. [Whole-admission replay]({REPORT})\n")
    (OUT / "readiness.md").write_text(ledger.replace(marker, "\n" + note + marker))


if __name__ == "__main__":
    main(sys.argv[1])
