# Stage 572 — Full frozen resident matrix with SQLite WAL

The SQLite WAL candidate met **p95 ≤ 65 ms in 4 of 5 timed resident runs** in the complete frozen ext4 guest matrix. The exact candidate release tree is `e124b466f566dfc8a4b02da95aaf6184c504e0a4`. The prior paired campaign recorded one short-history WAL run at 67.20 ms. These results establish the current guest campaign on its pinned workload and conditions. [Earlier paired comparisons](status-569-wal-long-history.md)

| Objects | Initial history | Run | Complete p50 (ms) | Complete p95 (ms) | Establishment (s) | Fresh recovery (s) |
| ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 2 | 8 | Functional check | 16.76 | 17.45 | 0.03 | 0.06 |
| 2 | 8 | Timed | 18.42 | 26.39 | 0.04 | 0.64 |
| 256 | 8 | Timed | 55.17 | 63.68 | 0.78 | 10.62 |
| 2 | 128 | Timed | 17.70 | 24.35 | 0.55 | 1.13 |
| 256 | 128 | Timed | 53.22 | 57.93 | 9.35 | 19.60 |
| 256 | 8 | Repeat | 55.22 | 82.55 | 0.77 | 10.75 |

The functional check ran two transitions. Each timed run used eight warmups and 128 samples after establishment. All six runs matched the frozen original products and recovered the exact last response in a fresh process without adding an event. In every timed run, 136 complete original observations matched the reference. Establishment and fresh recovery are reported separately from the warm resident statistic.

In the short-history repeat, the seven slowest complete samples had median commit-and-recovery time of 64.15 ms, compared with 36.27 ms for the other 121 samples. Median preparation was 13.99 versus 13.63 ms, and delivery was 8.75 versus 4.59 ms. The largest observed separation is inside the commit interval. That interval includes application and storage work, so it leaves the exact cause open.

The file Journal remains the release candidate while storage format compatibility, migration, competing writers, checkpoint pressure and qualified deployment-device power-loss tests are evaluated. Exact-source correspondence and release validation also remain open. [WAL process recovery](status-571-wal-process-recovery.md) · [Readiness ledger](readiness.md)

The [evidence packet](evidence/wal-resident-matrix572/archive-index.json) includes the scoped source patch, build and dependency records, frozen manifests, all sampled resident timings, and exact comparison and restart receipts. Run `python3 -B verify_packet.py` from the evidence directory to recheck the archived bindings and ranks.
