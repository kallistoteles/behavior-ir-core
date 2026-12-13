# Stage 569 — Resident WAL comparison after 128 history steps

This extends the [Stage 568 comparison](status-568-current-wal-resident-comparison.md) using the same two release binaries, exact source trees, 256 objects, eight warmups and 128 measured one-object transitions per run. Both history lengths use the frozen original workload and product manifests. The 128-step comparison ran on the same ext4 guest as Stage 568.

| Starting history | Order | Transport | Complete p50 (ms) | Complete p95 (ms) | Commit p95 (ms) |
| ---: | ---: | --- | ---: | ---: | ---: |
| 8 | 1 | File Journal | 55.74 | 75.63 | 51.26 |
| 8 | 2 | SQLite WAL | 56.57 | 60.63 | 40.53 |
| 8 | 3 | SQLite WAL | 53.83 | 67.20 | 45.22 |
| 8 | 4 | File Journal | 57.99 | 95.33 | 68.96 |
| 128 | 1 | File Journal | 58.15 | 86.55 | 65.31 |
| 128 | 2 | SQLite WAL | 53.17 | 58.88 | 37.95 |
| 128 | 3 | SQLite WAL | 53.87 | 63.45 | 38.91 |
| 128 | 4 | File Journal | 55.63 | 65.97 | 45.47 |

The WAL-minus-file p95 difference after 128 steps is -27.66 ms in the file-then-WAL pair and -2.51 ms in the WAL-then-file pair. All four longer-history runs reproduced the 812 frozen product bindings and 136 complete observations. A fresh process recovered each exact response and verified that it had added no event. The SQLite verifier read each canonical UTF-8 payload from the closed WAL database. The prospective per-file bound was 128 MiB because the original Journal payloads already contain 77,126,144 bytes before SQLite page overhead.

Across the two history lengths, SQLite WAL had lower p95 in 4 of 4 adjacent pairs. It met 65 ms in 3 of 4 runs. The File Journal met it in 0 of 4. The comparison covers two large frozen workload cells. Choosing WAL still requires the full frozen matrix, format migration, WAL-specific failures and competing writers, and power-loss tests on the intended device.

The [evidence packet](evidence/wal-long-history569/archive-index.json) includes the exact source patch, build and dependency records, frozen bindings, per-transition timings and restart receipts. Run `python3 -B verify_packet.py` from the evidence directory to recheck the archived bindings and ranks.
