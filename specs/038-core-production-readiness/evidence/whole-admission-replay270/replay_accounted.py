"""Account for the isolated translator from the host without sharing its library path."""

import json
import os
from pathlib import Path
import signal
import subprocess
import time

from replay_whole import LABEL, limits, load, PREVIOUS, ROOT, resources, replay, TIME


def main():
    prior = load("whole269-receipt.json")
    retained = json.loads((ROOT / "scope.json").read_bytes())
    assert prior["exit"] == 137 and prior["stop"] is None
    assert replay.digest(ROOT / (LABEL + ".llbc")) == retained["input"]
    assert replay.digest(ROOT / "translator") == retained["compiler"]
    paths = {str(PREVIOUS / name): str(ROOT / name) for name in ("translator", "tmp", "generated")}
    paths[str(PREVIOUS / "whole269.llbc")] = str(ROOT / (LABEL + ".llbc"))
    command = [paths.get(word, "/whole270.llbc" if word == "/whole269.llbc" else word) for word in prior["argv"]]
    assert command.count("/whole270.llbc") == 2 and "/translator" in command
    replay.ROOT = ROOT
    replay.free()
    usage = ROOT / "accounted-usage.txt"
    log_out = ROOT / "accounted.stdout"
    log_err = ROOT / "accounted.stderr"
    scope = {"source": retained["source"], "input": retained["input"], "compiler": retained["compiler"],
             "host_wrapper": replay.digest(Path(TIME)), "meminfo_before": resources(),
             "argv": [TIME, "-v", "-o", str(usage), *command], "wall_seconds_limit": 720,
             "address_bytes_limit": 8 * 1024**3, "cpu_seconds_limit": 640, "output_bytes_limit": 16 * 1024**2}
    replay.save("accounted-scope.json", scope)
    start = time.monotonic()
    stop = None
    with log_out.open("xb") as out, log_err.open("xb") as err:
        process = subprocess.Popen(scope["argv"], stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                   env={"PATH": "/run/current-system/sw/bin", "LC_ALL": "C", "TZ": "UTC"},
                                   start_new_session=True, preexec_fn=limits)
        try:
            while process.poll() is None:
                replay.free()
                if time.monotonic() - start > scope["wall_seconds_limit"]:
                    raise TimeoutError("bounded whole-admission translation replay")
                time.sleep(1)
        except BaseException as error:
            stop = f"{type(error).__name__}: {error}"
        finally:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=10)
            replay.save("accounted-result.json", {"exit": process.returncode, "stop": stop,
                "wall_seconds": time.monotonic() - start, "usage": replay.digest(usage) if usage.is_file() else None,
                "stdout": replay.digest(log_out), "stderr": replay.digest(log_err), "meminfo_after": resources(),
                "products": {path.name: replay.digest(path) for path in sorted((ROOT / "generated").glob("*"))}})
    assert replay.digest(ROOT / (LABEL + ".llbc")) == retained["input"]
    assert stop is None, stop


if __name__ == "__main__":
    main()
