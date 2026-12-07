# Status 135 — frozen resident endpoint and restart matrix

2026-12-07 · All four frozen resident cells completed on the identical staged endpoint from [Status 133](status-133.md). Both two-object cells meet the 50/100 ms goals. Both 256-object cells exceed them. The production-readiness ledger remains at **15 complete and 37 open**.

## Complete action timings

The candidate includes the observed replay changes from 130, Store candidate reuse from 132 and guarded recovery reconstruction from 133. The executable hash is `634ea0f51c5781a2e4a6caa8ca62282db58b4a3f801d808428d93f8451c30af`. The runner bound it to the staged build, verified the archive members, the 1,631 Native954 input files and the 120 external model inputs, and used one logical CPU on the recorded Xeon X5670 Linux/ext4 host. Each case was measured after eight warmups. [Frozen workload](inputs/performance079.json) · [Matrix receipt](evidence/replay135/matrix.json.gz)

| Objects | Initial history steps | Previous 130 p50 / p95 | Candidate p50 / p95 | Candidate p95 including audits | Median commit including recovery |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 30.56 / 51.51 ms | 29.94 / 66.12 ms | 151.16 ms | 22.96 ms |
| 256 | 8 | 147.13 / 170.73 ms | 117.03 / 134.34 ms | 354.10 ms | 79.32 ms |
| 2 | 128 | 30.92 / 39.00 ms | 28.63 / 33.14 ms | 110.81 ms | 21.90 ms |
| 256 | 128 | 122.21 / 137.86 ms | 111.13 / 129.03 ms | 349.00 ms | 76.26 ms |

The complete interval starts before decode and includes exact preparation, recovery support, durable transition publication and reply delivery. The extra audit materialization is charged separately. The independent ordinary in-memory reference comparison has its own interval. The previous 130 matrix ran separately, and the new supervisor records sampled direct-process memory and I/O in addition to its own CPU and the waited child's usage. The comparison describes those runs under the same frozen workload. The standalone component probes remain the direct comparisons of individual changes.

The remaining gaps at 256 objects are **61–67 ms at p50** and **29–34 ms at p95**. The commit interval alone has a median of 76–79 ms, and preparation has a median near 28 ms in both large cells. [Independent recomputation](evidence/replay135/independent.json)

## Original observations and resources

There were **512 measured transitions and 32 warmups**. All **544 pairs** retain the eight original observations. The **3,008 independently retained files (192,927,854 bytes)** match the exact frozen original products. All four fresh-process restarts reconstruct the original response and exact history without appending an event.

| Objects | Initial history steps | Session establishment | Fresh restart after measured history | Sampled peak endpoint RSS | Sampled peak restart RSS | Sampled temporary product size |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 0.06 s | 1.23 s | 24.5 MiB | 13.9 MiB | 4.2 MiB |
| 256 | 8 | 1.65 s | 27.45 s | 583.6 MiB | 198.5 MiB | 81.0 MiB |
| 2 | 128 | 0.97 s | 2.22 s | 34.5 MiB | 17.2 MiB | 4.8 MiB |
| 256 | 128 | 21.59 s | 50.69 s | 1,016.7 MiB | 343.2 MiB | 94.8 MiB |

Peak memory is the sampled kernel high-water mark of the direct benchmark process. That process includes reference execution and audits, and the measure applies to that entire workload. The raw timing retains contiguous 1/8/32/128-operation totals. The retained per-file maps and the verified original archive permit exact recovery of the original product copies retired between cells. Eleven older binary copies were reclaimed only after verifying their archived bytes and retaining restoration metadata. [Original and retirement evidence](evidence/replay135/retirement-ledger.json)

[Status 134](status-134.md) supplies the passing 23 Journal integration tests and exercised process interruption cases for these candidate libraries. The matrix here covers resident action timing, establishment, contiguous amortization, process restart and sampled resource use. Timed invalidation, competing writers, uncertainty and physical delivery-failure lifecycle cases remain open. Actual-source P1–P8, final canonical validation, deployment qualification and independent release acceptance also remain open. Production remains on Native954.
