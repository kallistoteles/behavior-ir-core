"""Reproduce the 128-step Stage 158 workload in reversed release order."""

import recheck
import run


if __name__ == "__main__":
    run.main("confirm-profile.json", "runs-confirm")
    recheck.main("runs-confirm", expected_files=812, expected_cases=1, output="independent-confirm.json")
