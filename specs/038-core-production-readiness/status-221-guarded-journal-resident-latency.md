# Stage 221 — Resident latency on the guarded Journal candidate

The guarded Journal runtime tree `ebc8b1256d3907aafe90f78db8ee03a8472f75da` meets the resident p95 limit of 65 ms in 5 of 5 measured LegacySync cohorts on the local ext4 guest. Each cohort uses the frozen workload and 128 measured operations after eight warmups. The smoke case checks exactness before the measured campaign. [Audit](evidence/guarded-journal-latency221/audit.json) · [Raw timestamps and product bindings](evidence/guarded-journal-latency221/archive-index.json)

| Cohort | Objects | Initial events | p50 (ms) | p95 (ms) | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| 02-n2-h8-candidate | 2 | 8 | 22.68 | 23.95 | Pass |
| 03-n256-h8-candidate | 256 | 8 | 55.99 | 58.50 | Pass |
| 04-n2-h128-candidate | 2 | 128 | 22.57 | 30.69 | Pass |
| 05-n256-h128-candidate | 256 | 128 | 57.02 | 62.10 | Pass |
| 06-n256-h8-candidate | 256 | 8 | 57.96 | 59.91 | Pass |

The interval includes request decoding, preparation, durable commit and performed response delivery. The report uses nearest-rank p95 for acceptance and reports p50 for diagnosis. Every recorded operation compares the eight original observations with the independent in-memory execution. The campaign matches 3,721 frozen products and 682 full observation pairs, and 6 fresh processes recover the original response without appending.

Establishment and cold recovery are recorded separately. The endpoint and allocator use the same release settings and pinned jemalloc as Stage 207. The candidate had completed the separate repository and package checks before the measured cohorts began. This qualifies the numeric target only in the passing cells of this guest profile. The intended physical deployment, full lifecycle and source proof requirements remain open. [Source-bound release and recovery checks](status-220-guarded-journal-release-qualification.md)
