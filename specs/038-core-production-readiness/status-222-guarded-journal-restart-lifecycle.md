# Stage 222 — Recovery across the guarded Journal lifecycle

All 16 fresh processes reopened the exact recorded prefix of the guarded Journal candidate, returned the original reply byte for byte, and preserved every file name and payload in the journal. The four resident workloads reused the exact Stage 221 executable and its previously validated products. An independent audit recomputed the expected prefixes from the published product manifests and reference observations. [Audit](evidence/guarded-journal-lifecycle222/audit.json) · [Raw receipts and checks](evidence/guarded-journal-lifecycle222/archive-index.json)

## Fresh-process recovery

| Objects | Initial events | After 1 (s) | After 8 (s) | After 32 (s) | After 128 (s) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 0.054 | 0.083 | 0.178 | 0.558 |
| 2 | 128 | 0.540 | 0.575 | 0.656 | 1.025 |
| 256 | 8 | 1.048 | 1.507 | 3.067 | 8.784 |
| 256 | 128 | 8.633 | 8.958 | 10.480 | 16.399 |

Each cell records one fresh process on guest ext4. The timing includes program and Store opening, Session recovery, delivery to a synchronized file, and post-delivery identity and byte checks. The filesystem page cache was left in its normal state. For 256 objects and 128 initial events, logical journal data grows from 15.28 to 70.10 MiB between the first and last checkpoints. The restarted process's peak RSS from GNU time grows from 161.2 to 292.6 MiB.

## Establishment and contiguous operations

| Objects | Initial events | Establishment (s) | First operation (s) | First 8 (s) | First 32 (s) | First 128 (s) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 0.032 | 0.022 | 0.188 | 0.726 | 2.939 |
| 2 | 128 | 0.480 | 0.026 | 0.176 | 0.740 | 2.981 |
| 256 | 8 | 0.695 | 0.061 | 0.487 | 1.857 | 7.211 |
| 256 | 128 | 8.115 | 0.060 | 0.449 | 1.990 | 7.535 |

The totals are sums from each actual recorded sequence, starting with its first operation after establishment. Those operations include the warmup transitions excluded from the resident latency statistic. The audit separately retains warmed-operation sums, independent-comparison costs, and program, initial journal and history acquisition spans. The 65 ms p95 criterion applies to resident operations. [Resident measurements](status-221-guarded-journal-resident-latency.md)

Across all 16 receipts the evidence audit rejected each substituted reply, history, append status, failed-process status and altered journal manifest. Invalidation, contention, acknowledgment and failed delivery still need the lifecycle integration evidence for this exact candidate. Qualification of the intended durable deployment remains open.
