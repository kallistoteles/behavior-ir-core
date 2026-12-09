"""Reclaim two closed, reproducible executables while keeping the red evidence."""
import json
import os
from pathlib import Path
import stat
import sys

R = Path("/data/repos/behavior-ir-core-033")
F = R / "specs/038-core-production-readiness"
P = Path("/var/tmp/behavior-ir-core036-v2/w039")
E = F / "evidence"
sys.path[:0] = [str(R / "experiments/kernel037"), str(F / "inputs")]
from runner import allocation_check, guarded, read
from run import select_allocation
from retention_io068 import sync_retained
from admission_native081 import checked_file

allocation_check(select_allocation(F, "phase106"))
assert not guarded(P / "active-tree.json").exists()
red_path = E / "codec136-red/result.json"
suite_path = E / "codec136-tests-red/result.json"
red = json.loads(read(red_path))
suite = json.loads(read(suite_path))
for result in (red, suite):
    for name, command in result["commands"].items():
        assert command["group_empty"] and command["stop_reason"] is None
        assert command["exit_code"] == (101 if name == "codec-red" else 0)
failure_path = E / "codec136-tests-red/codec-red.stdout.txt"
failure = read(failure_path)
assert b"unwrap_err()" in failure and b"`Ok` value" in failure and b"test result: FAILED" in failure

probe = guarded(Path("/dev/shm") / f"behavior-core136-codec-red-{os.getuid()}" / "roundtrip136")
test = guarded(P / "tmp/codec136-tests-red/journal_backend")
assert red["artifacts"]["probe"]["path"] == str(probe)
assert suite["commands"]["codec-red"]["argv"][0] == str(test)
build = suite["commands"]["build-journal_backend"]["argv"]
assert build[build.index("-o") + 1] == str(test)
probe_check = checked_file(probe, 16 * 1024**2)
assert probe_check == red["artifacts"]["probe"]
test_check = checked_file(test, 16 * 1024**2)
for path in (probe, test):
    info = path.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_uid == os.getuid() and info.st_nlink == 1

receipt = dict(format="core038.codec136-red-retirement.v1",
               red_result=checked_file(red_path, 1024**2), red_suite=checked_file(suite_path, 1024**2),
               failure=checked_file(failure_path, 1024**2), executable_inputs=[probe_check, test_check],
               exact_red_products_retained=True,
               scope="Two owned, closed, reproducible executable products. Exact recorded inputs, build commands, logs and red journal documents remain.")
ledger = guarded(E / "codec136-red-retirement.json")
with ledger.open("x") as stream:
    json.dump(receipt, stream, indent=2)
    stream.write("\n")
sync_retained([ledger], [E])
for path, row in ((probe, probe_check), (test, test_check)):
    assert checked_file(path, 16 * 1024**2) == row
    path.unlink()
sync_retained([], [probe.parent, test.parent])
assert not probe.exists() and not test.exists()
print(sum(row["bytes"] for row in (probe_check, test_check)), "closed executable bytes reclaimed")
