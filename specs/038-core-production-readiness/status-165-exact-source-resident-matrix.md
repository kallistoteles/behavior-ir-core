# Stage 165 — Exact-source resident matrix

The selected file-backed release candidate matched every independently archived product in the four resident cells. 4 of four cells met the 50 ms p50 and 100 ms p95 targets on isolated tmpfs. Release qualification remains open because the frozen physical workload could not be admitted and because fault, invalidation and full source-correspondence work remains.

## Subject and results

The runtime was built from commit `29bc261f8084` and Git tree `245551cf376c2b726c70d86e11f6d8e5dde37e5a`. The isolated build recompiled the five linked native libraries and the endpoint, verified the native Git blobs, verified the 120 Model source files and separately pinned external library bytes, and removed the attribution hooks from the harness. Runtime source bytes came from Git. The build used the pinned Rust compiler and linker with opt-level 3, 16 codegen units, overflow checks and the x86-64 target. The executed binary SHA-256 was `e438807aa699fbcd70368a1218c79cc94101f46ab4c27e49523b5f33599febf4`. [Release source](https://github.com/kallistoteles/behavior-ir-core/tree/29bc261f80842fdfe0000680573b19db0a382d52) · [Build receipt](evidence/resident165/build.json.gz) · [Harness and controllers](evidence/resident165/qualification-code.tar.gz)

| Objects | Initial history | Requested reply p50 / p95 (ms) | With audit p50 / p95 (ms) | With audit and reference p50 / p95 (ms) | Establishment (ms) | Fresh process recovery (ms) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 6.61 / 7.52 | 63.42 / 69.55 | 123.35 / 135.06 | 38.05 | 728.48 |
| 256 | 8 | 47.69 / 56.30 | 224.24 / 255.38 | 354.47 / 401.55 | 819.64 | 14295.52 |
| 2 | 128 | 6.36 / 7.24 | 61.14 / 68.26 | 119.22 / 132.82 | 575.90 | 1319.79 |
| 256 | 128 | 49.99 / 58.03 | 231.29 / 257.13 | 364.55 / 402.57 | 10722.49 | 26766.05 |

The requested reply interval starts before decode and includes Session preparation, exact-parent commit and recovery support, output write, file and directory sync, and sink drop. Rust's file drop does not return a close error. The audit interval adds the eight complete original products, their independent Journal reads and gzip retention. The reference interval includes the separate in-memory execution and archival of its observations. Fresh-process recovery checks the durable-format response and absence of an appended event after program and Session reconstruction. Each cell has one such recovery observation. Publication and delivery ran on tmpfs, where sync calls cannot establish ext4 durability.

The 256-object, 128-step median was 49.99408 ms. Its margin to 50 ms was less than 0.02 ms in this run.

The nearest-rank percentiles use 128 retained measurements per cell after eight recorded warmups. The two-operation smoke uses the specified population of two and an eight-step prefix. In all, 546 operations match all eight original observations and all five fresh processes recover the exact response without an append. The four resident cells match 3,008 previously published file digests, including compressed full observation values, histories, support, replies and restart contracts. The smoke matches 21 file digests derived from the two-operation prefix and verifies its restart contract against the archived genesis and final event. The expected digests were frozen before the measurements and checked against both Stage 154's immutable Git manifests and the Stage 145 original archive. An independent checker rehashed the outputs, read the full observation pairs, recomputed the quantiles and rejected a changed event digest and a changed p95. [Frozen expectations](evidence/resident165/freeze.json.gz) · [Independent recheck](evidence/resident165/independent.json) · [Raw process and recovery evidence](evidence/resident165/run-processes.tar.gz)

## Lifecycle and resources

These elapsed times add establishment to the first contiguous operations, including the recorded warmups where applicable. Other setup, full audits and reference work are reported separately in the timing rows. No amortization claim uses arithmetic on separate medians.

| Objects | Initial history | 1 operation (ms) | 8 operations (ms) | 32 operations (ms) | 128 operations (ms) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 44.9 | 93.2 | 260.6 | 898.0 |
| 256 | 8 | 861.3 | 1132.9 | 2135.5 | 6860.9 |
| 2 | 128 | 582.0 | 625.4 | 772.4 | 1399.1 |
| 256 | 128 | 10765.5 | 11043.2 | 12068.5 | 16995.6 |

The endpoint was pinned to CPU 0. The separate supervisor recorded CPU, block I/O counters, process RSS samples and artifact bytes outside endpoint timing. The largest sampled endpoint high-water RSS was 1008.3 MiB. The largest sampled owned scope was 355.1 MiB under the 1 GiB diagnostic cap. The receipt includes per-case program preparation, analysis, journal creation, history acquisition and audit amounts. [Timing summary](evidence/resident165/matrix.json) · [Diagnostic resource profile](evidence/resident165/diagnostic-profile.json)

The frozen physical host check matched the expected CPU, OS and root device. It found 1,050,869,760 free root bytes against 8,589,934,592 required and 3,826,569,216 free data bytes against 4,009,754,624 required. Both the allocation named by the workload and the latest published continuation allocation had expired on the original boot clock. The physical run did not start. No reserve or filesystem premise was changed. [Physical admission](evidence/resident165/admission.json) · [Frozen workload](inputs/performance.json)

The physical latency gate still requires the selected exact source and its frozen ext4 profile. Stage 162 measured the file arm at 69.04 ms p50 and 93.13 ms p95 in one smaller 256-object cohort, with a different measurement profile. This matrix does not replace that diagnostic or qualify the physical product. Changed program, profile, policy and release cases, competing writers, invalidation, lost acknowledgment, failed write and final flush, and the complete deployment storage lifecycle still require evidence on the final candidate. All P1–P8, language and authority, and independent release requirements retain their existing scope. T030–T032 and T048–T049 remain open. [Stage 162 ext4 diagnostic](status-162-native-wal-journal.md)
