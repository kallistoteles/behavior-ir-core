# Stage 214 — Resident latency on the corrected candidate

The corrected Core runtime tree `ffa1f61296fc09d80fabf8d00813e72440d49fb6` meets the resident p95 limit of 65 ms in 3 of 5 measured LegacySync cohorts on the local ext4 guest. Each cohort uses the frozen workload and 128 measured operations after eight warmups. The smoke case separately checks exactness. [Audit](evidence/corrected-candidate-latency214/audit.json) · [Raw timestamps and product bindings](evidence/corrected-candidate-latency214/archive-index.json)

| Cohort | Objects | Initial events | p50 (ms) | p95 (ms) | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| 02-n2-h8-candidate | 2 | 8 | 22.25 | 50.74 | Pass |
| 03-n256-h8-candidate | 256 | 8 | 56.00 | 60.09 | Pass |
| 04-n2-h128-candidate | 2 | 128 | 21.37 | 53.33 | Pass |
| 05-n256-h128-candidate | 256 | 128 | 55.30 | 74.60 | Miss |
| 06-n256-h8-candidate | 256 | 8 | 54.66 | 67.26 | Miss |

The interval includes request decoding, preparation, durable commit and performed response delivery. The report uses nearest-rank p95 for acceptance and reports p50 for diagnosis. Every recorded operation compares the eight original observations with the independent in-memory execution. The campaign matches 3,721 frozen products and 682 full observation pairs, and 6 fresh processes recover the original response without appending.

Establishment and cold recovery are recorded separately. The endpoint and allocator use the same release settings and pinned jemalloc as Stage 207. The candidate had completed the separate repository and package checks before the measured cohorts began. This qualifies the numeric target only in the passing cells of this guest profile. The intended physical deployment, full lifecycle and source proof requirements remain open. [Source-bound release and recovery checks](status-213-reference-fix-release-qualification.md)
