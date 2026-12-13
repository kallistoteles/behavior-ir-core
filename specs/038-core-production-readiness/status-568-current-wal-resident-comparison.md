# Stage 568 — Resident WAL comparison on current source

The WAL comparison holds the source from Stage 556 fixed and changes how the Journal persists each original recovery-support record and event. It retains the normal durable response delivery. This is a guest comparison of one large resident case and a small functional check. The full assembly, deployment and production qualification remain separate.

| Run | Transport | Complete p50 (ms) | Complete p95 (ms) | Commit p95 (ms) | p95 ≤ 65 ms |
| --- | --- | ---: | ---: | ---: | --- |
| 1 | File Journal | 55.74 | 75.63 | 51.26 | Missed |
| 2 | SQLite WAL | 56.57 | 60.63 | 40.53 | Met |
| 3 | SQLite WAL | 53.83 | 67.20 | 45.22 | Missed |
| 4 | File Journal | 57.99 | 95.33 | 68.96 | Missed |

The WAL-minus-file p95 difference is -14.99 ms in the file-then-WAL pair and -28.13 ms in the WAL-then-file pair. Each timed run used 256 objects, an eight-transition established history, eight warmups and 128 measured one-object transitions on the same ext4 guest and pinned CPU. Each run reproduced the 692 original product bindings and 136 complete observations, including the exact response after a fresh restart with no additional event. The small check also matched its original products and recovered without a further transition.

The file arm used tree `e243df32177066585a9ec9e0e5d15edd9b4f2db5`. The WAL arm used tree `e124b466f566dfc8a4b02da95aaf6184c504e0a4`. SQLite 3.54.1 stores each original canonical payload under its original logical name. Support and event each commit in a separate FULL-synchronized WAL transaction under the existing Journal writer lock. Reading an uncertain publication still completes a FULL checkpoint and directory synchronization. The external checker matched the text bytes stored in the closed WAL database to their frozen file-product digests, including the response and unchanged history after restart. The two arms use distinct pinned release binaries.

This comparison provides insufficient evidence for replacing the File Journal based on latency. A storage change also needs WAL-specific failure and concurrent-writer testing, a compatible migration path, and power-loss qualification on the intended filesystem and deployment device.

The [evidence packet](evidence/wal-resident-comparison568/archive-index.json) contains the source patch, build and dependency records, frozen manifests, all sampled timings, and exact comparison and restart receipts. Run `python3 -B verify_packet.py` from the evidence directory to recheck the archived bindings and independently recalculate the ranks.
