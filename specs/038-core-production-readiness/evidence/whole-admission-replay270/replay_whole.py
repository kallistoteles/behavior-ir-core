"""Repeat strict whole-admission translation with process resource accounting."""

import json
from pathlib import Path
import resource
import subprocess
import sys

ROOT = Path(__file__).absolute().parent
PREVIOUS = ROOT.parent / "integrated269"
TIME = "/nix/store/ymdhq2d0r468ygxsxy38wmalmb4xqjhx-time-1.10/bin/time"
LABEL = "whole270"

sys.path.insert(0, str(ROOT.parent / "admission226"))
import replay


def load(name):
    return json.loads((PREVIOUS / name).read_bytes())


def resources():
    report = {}
    for row in Path("/proc/meminfo").read_text().splitlines():
        key, value = row.split(":", 1)
        if key in ("MemTotal", "MemAvailable", "SwapTotal", "SwapFree"):
            report[key] = value.strip()
    return report


def limits():
    for category, bound in ((resource.RLIMIT_AS, 8 * 1024**3), (resource.RLIMIT_CPU, 640),
                            (resource.RLIMIT_FSIZE, 16 * 1024**2), (resource.RLIMIT_CORE, 0)):
        resource.setrlimit(category, (bound, bound))


def main():
    previous = load("result.json")
    assert previous["exit"] == 137 and not previous["products"]
    assert load("all-core-tests.json")["receipt"]["exit"] == 0
    assert load("whole269-receipt.json")["stop"] is None
    replay.ROOT = ROOT
    replay.release_limits = limits
    replay.free()
    for old, new in (("whole269.llbc", LABEL + ".llbc"), ("translator", "translator")):
        subprocess.run(["cp", "--reflink=auto", "-p", PREVIOUS / old, ROOT / new], check=True, timeout=60)
    intermediate = replay.digest(ROOT / (LABEL + ".llbc"))
    compiler = replay.digest(ROOT / "translator")
    assert intermediate == previous["input"]
    assert compiler == load("scope.json")["translator"]
    replay.save("scope.json", {"source": previous["source"], "input": intermediate, "compiler": compiler,
                               "limits": load("scope.json"), "meminfo_before": resources(),
                               "time_tool": replay.digest(Path(TIME)), "native_build_complete": True})
    output = ROOT / "generated"
    code = replay.safe_cmd(LABEL, [TIME, "-v", "-o", "/output/usage.txt", "/translator", *replay.OPTIONS,
                                  "-dest", "/output", f"/{LABEL}.llbc"], output, 720)
    assert replay.digest(ROOT / (LABEL + ".llbc")) == intermediate
    assert replay.digest(ROOT / "translator") == compiler
    usage = output / "usage.txt"
    replay.save("result.json", {"source": previous["source"], "input": intermediate, "exit": code,
        "usage": replay.digest(usage) if usage.is_file() else None, "meminfo_after": resources(),
        "products": {path.name: replay.digest(path) for path in sorted(output.glob("*")) if path != usage}})


if __name__ == "__main__":
    main()
