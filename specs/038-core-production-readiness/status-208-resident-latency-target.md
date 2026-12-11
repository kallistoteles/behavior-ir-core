# Stage 208 — Resident latency acceptance

On 2026-12-11 the project owner set **p95 ≤ 65 ms** as the resident latency acceptance criterion for each frozen complete LegacySync workload cell. p50 is reported for diagnosis. The measured interval includes request decoding, preparation, durable commit and performed reply delivery. The criterion applies prospectively to release qualification. [SC-005](spec.md#success-criteria) · [Frozen workload and statistics](inputs/performance.json)

All five measured cohorts of the combined Journal tree in Stage 207 meet the new numeric threshold. The three 256-object cohorts have p95 of 58.95–64.45 ms. Four of five merged-runtime cohorts meet the threshold. In the first 256-object cohort with eight initial events, the merged runtime reaches 66.94 ms. [Stage 207 run](status-207-current-file-journal-latency.md) · [Recalculation from raw samples](evidence/latency-target208.json)

| Trial | Objects | Initial history | p50 (ms) | p95 (ms) | Numeric result |
| --- | ---: | ---: | ---: | ---: | --- |
| 03-n2-h8-git | 2 | 8 | 21.50 | 23.28 | Pass |
| 04-n2-h8-combined | 2 | 8 | 21.05 | 23.45 | Pass |
| 05-n256-h8-combined | 256 | 8 | 56.29 | 64.45 | Pass |
| 06-n256-h8-git | 256 | 8 | 55.07 | 66.94 | Miss |
| 07-n2-h128-combined | 2 | 128 | 20.76 | 22.47 | Pass |
| 08-n2-h128-git | 2 | 128 | 20.81 | 23.35 | Pass |
| 09-n256-h128-git | 256 | 128 | 53.67 | 59.06 | Pass |
| 10-n256-h128-combined | 256 | 128 | 54.59 | 58.95 | Pass |
| 11-n256-h8-git | 256 | 8 | 54.12 | 63.79 | Pass |
| 12-n256-h8-combined | 256 | 8 | 54.28 | 60.78 | Pass |

Each row uses nearest rank over the original 128 samples after eight warmups. The two smoke cohorts are excluded. The numeric reassessment uses completed measurements on a local ext4 guest. Release qualification still requires fresh evidence for the final integrated release and its supported deployment configuration, including the complete lifecycle requirements. [Production-readiness ledger](readiness.md)
