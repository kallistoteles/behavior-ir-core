"""Recompute storage quantiles and validate the captured sync calls."""

from contextlib import closing
import json
from math import ceil
from pathlib import Path
import re
import sqlite3

from storage_probe import HERE, check_wal, data, dump, identity, inputs


def quantile(values, p):
    return sorted(values)[ceil(len(values) * p / 100) - 1]


def trace_results(path):
    windows = {}
    active = None
    seq = []
    for line in path.read_text().splitlines():
        marker = re.search(r'/mark-(files|wal)-(begin|end)-(support|event)".*O_RDONLY', line)
        if marker:
            arm, boundary, phase = marker.groups()
            key = (arm, phase)
            if boundary == "begin":
                assert active is None and key not in windows
                active, seq = key, []
            else:
                assert active == key
                windows[key] = seq
                active = None
        elif active is not None:
            call = re.search(r'\b(fsync|fdatasync|rename|renameat|renameat2)\(', line)
            if call:
                assert re.search(r' = 0(?:\s|$)', line)
                seq.append(line)
    expected = {(arm, phase) for arm in ("files", "wal") for phase in ("support", "event")}
    assert windows.keys() == expected and active is None
    ds = {}
    for (arm, phase), lines in windows.items():
        sync_total = sum(bool(re.search(r'\b(?:fsync|fdatasync)\(', line)) for line in lines)
        renames = sum(bool(re.search(r'\brename(?:at2?)?\(', line)) for line in lines)
        if arm == "files":
            assert sync_total == 2 and renames == 1
        else:
            assert sync_total == 1 and renames == 0
            assert len(lines) == 1 and "core.sqlite-wal" in lines[0]
        ds[f"{arm}.{phase}"] = {"syncs": sync_total, "renames": renames, "calls": lines}
    return ds


def main():
    profile_raw = data(HERE / "profile.json")
    profile = json.loads(profile_raw)
    raw = data(HERE / "result.json")
    report = json.loads(raw)
    assert report["status"] == "passed_diagnostic" and report["profile"] == identity(profile_raw)
    assert not report["production_acceptance"]
    prefix, operations, pins = inputs(profile)
    assert report["fixtures"] == pins and len(pins) == 89
    on_disk = Path(report["owned_directory"])
    out = []
    for idx, (arm, row) in enumerate(zip([a for order in profile["orders"] for a in order], report["runs"], strict=True)):
        assert row["mode"] == arm and row["exact_reopened"]
        rows = row["samples"]
        assert len(rows) == profile["warmup"] + profile["samples"]
        assert all(r["operation"] == op.id and r["position"] == op.event.head[0] and
                   r["total_ns"] == r["support_ns"] + r["event_ns"]
                   for r, op in zip(rows, operations, strict=True))
        saved = on_disk / f"{idx//2}-{arm}"
        if arm == "wal":
            # A read-only URI protects the retained database during comparison.
            with closing(sqlite3.connect(saved.joinpath("core.sqlite").as_uri() + "?mode=ro", uri=True)) as db:
                check_wal(db, prefix, operations)
        else:
            for event in prefix:
                assert data(saved / event.filename) == event.payload
            for op in operations:
                assert data(saved / op.filename) == op.support
                assert data(saved / op.event.filename) == op.event.payload
        measured = rows[profile["warmup"]:]
        quantiles = {k:{f"p{p}":quantile([row[k] for row in measured], p) for p in (50, 95)}
                     for k in ("support_ns", "event_ns", "total_ns")}
        out.append({"sequence":idx//2, "arm":arm, "latency":quantiles,
                    "establishment_ns":row["establishment_ns"], "close_ns":row["close_ns"]})
    traced = trace_results(HERE / "syscalls.log")
    result = {"format":"core038.resident161-stored-recheck.v1", "result":identity(raw),
              "bound_archive_files":len(pins), "stored_exact_reopen":True,
              "quantiles":out, "trace":traced, "production_acceptance":False}
    dump(HERE / "independent.json", result)
    for row in out:
        print(row["sequence"], row["arm"], row["latency"]["total_ns"])
    print({name:[row["syncs"],row["renames"]] for name,row in traced.items()})


if __name__ == "__main__":
    main()
