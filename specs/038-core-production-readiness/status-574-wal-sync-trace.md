# Stage 574 — Durability timing in a resident WAL replay

The traced WAL replay used the exact release binary from the [full resident matrix](status-572-wal-resident-matrix.md) on 256 objects with an eight-step starting history, eight warmups and 128 measured continuations. All 692 frozen product bindings and 136 complete original observations matched. A fresh process recovered the final response and history without appending.

The trace identified three WAL sync calls during each commit, followed by two response delivery syncs. A separate observer performed three Journal syncs after each delivery. These calls were checked against the exact reference, response and observation file boundaries. Deleting the response directory sync or inserting a foreign boundary into a commit made the partition check fail.

| Interval | Median for 121 ordinary samples (ms) | Median for seven slowest complete samples (ms) | p95 across 128 samples (ms) |
| --- | ---: | ---: | ---: |
| Complete durable result | 76.82 | 88.11 | 86.67 |
| Commit including recovery support | 50.92 | 56.70 | 55.59 |
| Observed WAL sync time within commit | 11.14 | 13.43 | 12.64 |
| Commit minus observed WAL sync time | 39.64 | 39.80 | 43.27 |
| Reply delivery | 8.29 | 18.61 | 10.10 |
| Observed reply sync time | 6.26 | 16.53 | 7.62 |
| Complete result minus the five observed product syncs | 59.30 | 58.99 | 62.98 |

The seven slow samples were selected by complete operation duration and kept fixed across rows. The reply syncs contributed the largest increase in this traced cohort. The remaining measured complete time had nearly the same median for the two groups. The trace changes timing and describes one cohort. The untraced repeat in Stage 572 had its largest separation in the commit interval. The results locate different sources of observed tail time across cohorts. Subtracting traced durations is diagnostic accounting and supplies no latency guarantee for a changed durability protocol or filesystem.

The [evidence packet](evidence/wal-sync-trace574/archive-index.json) contains the raw syscall trace, sample timings, exact recovery and product receipts, and the checked phase partition. Run `python3 -B verify_packet.py` from that directory to recompute the results.
