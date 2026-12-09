# Status 145 — composed release candidate on the frozen ext4 workloads

2026-12-09 · The composed release candidate preserved the exact outputs and recovered after restart in all four frozen resident workloads. One workload met both resident latency targets. The two 256-object workloads still exceed both targets. The production-readiness ledger remains at **15 complete and 37 open**.

The build reused the verified stage-144 Core library, then compiled Verify, Store, Engine, Models and the endpoint with optimization level 3. It includes the earlier replay and Store reuse changes, the guarded Journal recovery path and Engine's digest handoff. The endpoint hash is `022bcca3c9e25eed2803750af6e6dc6395bfd6de9d8ed2795c29e5176e9383ef`. The bound inputs include the exact 1,631 Native954 files and the 120 external model inputs. The measured transitions exercised the forwarded digest path. The ordinary reference used the original route. [Build and resource receipt](evidence/endpoint145/build.json.gz)

## Resident action timing

Times are in milliseconds. Each workload used eight warmups followed by 128 measured transitions. The complete interval includes decode, exact preparation, commit with recovery support and response delivery. The audit-inclusive column adds the full observation audit. Ordinary reference computation has a separate interval.

| Objects | Initial history steps | Previous matrix p50 / p95 | New matrix p50 / p95 | Median prepare | Median commit with recovery | Median delivery | Audit-inclusive p95 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 29.94 / 66.12 | 77.13 / 116.36 | 2.78 | 59.17 | 15.63 | 214.66 |
| 256 | 8 | 117.03 / 134.34 | 127.79 / 179.73 | 28.93 | 81.85 | 12.82 | 417.05 |
| 2 | 128 | 28.63 / 33.14 | 27.01 / 33.62 | 2.66 | 20.72 | 3.51 | 112.66 |
| 256 | 128 | 111.13 / 129.03 | 99.79 / 126.62 | 27.53 | 63.69 | 7.47 | 351.71 |

The first 2-object run and the 256-object, 8-step run were slower than the previous matrix. Preparation medians changed little. Commit and delivery varied, and different cells moved in different directions across the two runs. These are comparisons of observed runs on the same frozen workload. [Previous matrix](status-135.md) · [Frozen workload](inputs/performance079.json) · [New matrix](evidence/endpoint145/matrix.json.gz)

## Same-host control for the 2-object, 8-step workload

After the four workloads closed, the archived binary from the previous matrix and the new binary ran in that order on the same host and volume, with the same diagnostic bounds. The prior executable was restored byte for byte from the verified release archive. Each control ran eight warmups and 128 measured transitions, matched 692 retained files and recovered the original response and history in a fresh process. Times are in milliseconds.

| Run | Complete p50 / p95 | Median prepare | Median commit with recovery | Median delivery |
| --- | ---: | ---: | ---: | ---: |
| Previous binary, rerun | 28.58 / 31.15 | 2.97 | 21.84 | 3.70 |
| New binary, first measurement | 77.13 / 116.36 | 2.78 | 59.17 | 15.63 |
| New binary, rerun | 26.75 / 34.30 | 2.77 | 20.61 | 3.46 |

The initial slowdown did not repeat. Commit and delivery returned close to the archived binary's control values. These sequential runs characterize the variation in this workload. They leave the source of the variation unresolved. The 256-object workloads retain their measured latency misses. [Control runner](inputs/endpoint145/control.py) · [Control receipt](evidence/endpoint145/control.json.gz)

## Exact output, restart and scope

The four primary workloads contributed **512 measured transitions and 32 warmups**. All 544 matched the eight original observations. The runners also matched **3,008 independently retained files (192,927,854 bytes)** byte for byte and verified the original history and response in four fresh-process restarts, with no appended event. The per-workload evidence includes the raw timings, restart receipts and restoration maps. Duplicate payloads were retired after the comparisons, with the verified original archive and restoration metadata retained. [Per-workload evidence](evidence/endpoint145/) · [Separate recomputation from raw observations](evidence/endpoint145/independent.json)

The 256-object restart after a 128-step initial history took **54.01 seconds** in the controller's wall interval, with the supervisor sampling every 0.65 seconds. The sampled peak endpoint RSS was 1,017.5 MiB for that workload, which includes ordinary reference execution and audits. At 256 objects, the latency gaps against the 50/100 ms goals are **49.79–77.79 ms at p50** and **26.62–79.73 ms at p95**.

The diagnostic ran on one logical CPU on the recorded Xeon X5670 Linux/ext4 host. A separately declared allocation used a read-only host with the current owned output directory writable, a 4 GiB root-space floor, and up to 192 MiB more temporary space. The canonical 6 GiB root floor, combined charge limit, data-space floor and release conditions were preserved. These results establish behavior and timing for the diagnostic workload under that allocation. [Profile](inputs/endpoint145/profile.json) · [Matrix runner](inputs/endpoint145/matrix.py)

Timed invalidation, competing writers, uncertainty and physical delivery-failure lifecycle cases remain open. So do actual-source P1–P8, canonical qualification, deployment qualification and independent release acceptance. Production remains on Native954.
