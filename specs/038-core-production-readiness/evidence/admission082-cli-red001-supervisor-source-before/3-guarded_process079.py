"""Original process observations, with reserved PIDs filtered before access."""
import os
from pathlib import Path
PROTECTED_PIDS=frozenset({2217256})

def proc_rows():
    rows = {}
    ticks = os.sysconf("SC_CLK_TCK")
    page = os.sysconf("SC_PAGE_SIZE")
    for p in Path("/proc").iterdir():
        if not p.name.isdigit() or int(p.name) in PROTECTED_PIDS:
            continue
        try:
            raw = (p / "stat").read_text()
            f = raw[raw.rfind(")") + 2 :].split()
            pid = int(p.name)
            rows[pid] = {
                "pid": pid,
                "ppid": int(f[1]),
                "pgrp": int(f[2]),
                "start_ticks": int(f[19]),
                "state": f[0],
                "virtual_bytes": int(f[20]),
                "rss_bytes": int(f[21]) * page,
                "user_cpu_ns": int(int(f[11]) * 10**9 / ticks),
                "system_cpu_ns": int(int(f[12]) * 10**9 / ticks),
                "threads": int(f[17]),
            }
        except (OSError, ValueError, IndexError):
            continue
    return rows

