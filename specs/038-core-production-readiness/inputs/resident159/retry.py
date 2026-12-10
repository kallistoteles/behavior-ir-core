"""Retain the first failed attempt and finish the exact pair in a separate directory."""

from pathlib import Path
import unittest.mock

from monitor import scan_owned_bytes
import recheck
import run


def monitor_controls():
    root = Path("/dev/shm/core038-resident159")
    staged = root / "runs" / "control" / "journal-stage-2-54.tmp"
    vanished = FileNotFoundError(2, "renamed", str(staged))
    scan = unittest.mock.Mock(side_effect=[vanished, 4096])
    assert scan_owned_bytes(scan, root) == 4096 and scan.call_count == 2
    for missing in (root / "manifest.json", root.parent / staged.name):
        other = unittest.mock.Mock(side_effect=FileNotFoundError(2, "missing", str(missing)))
        try:
            scan_owned_bytes(other, root)
        except FileNotFoundError:
            assert other.call_count == 1
        else:
            raise AssertionError("invalid suppression of missing input")
    persistent = unittest.mock.Mock(side_effect=vanished)
    try:
        scan_owned_bytes(persistent, root)
    except FileNotFoundError:
        assert persistent.call_count == 8
    else:
        raise AssertionError("unbounded suppression of scan failure")
    print("Atomic rename, permanent and outside-path misses, and finite retry controls passed.", flush=True)


if __name__ == "__main__":
    monitor_controls()
    recheck.main(expected_files=714, expected_cases=2, expected_status="incomplete")
    run.main("retry-profile.json", "runs-retry")
    recheck.main("runs-retry", expected_files=812, expected_cases=1, output="independent-retry.json")
