# Stage 207 — Current file-Journal latency on local ext4

The combined tree missed the 50 ms p50 target and met the 100 ms p95 target in all 3 measured 256-object cohorts. Medians range from 54.28 to 56.29 ms and p95 from 58.95 to 64.45 ms. Each endpoint uses the same pinned jemalloc library and the existing file Journal on this guest's ext4 data volume. [Independent audit](evidence/file-journal207/audit.json)

| Run | Source | Objects | Initial history | Complete p50 / p95 (ms) | Commit with recovery p50 (ms) | Fresh process recovery (s) | Establishment plus first 128 operations (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 03 | Merged runtime | 2 | 8 | 21.50 / 23.28 | 16.95 | 0.59 | 2.79 |
| 04 | Combined PRs | 2 | 8 | 21.05 / 23.45 | 16.56 | 0.58 | 2.76 |
| 05 | Combined PRs | 256 | 8 | 56.29 / 64.45 | 38.16 | 9.29 | 7.94 |
| 06 | Merged runtime | 256 | 8 | 55.07 / 66.94 | 37.34 | 9.30 | 7.91 |
| 07 | Combined PRs | 2 | 128 | 20.76 / 22.47 | 16.42 | 1.06 | 3.13 |
| 08 | Merged runtime | 2 | 128 | 20.81 / 23.35 | 16.31 | 1.06 | 3.15 |
| 09 | Merged runtime | 256 | 128 | 53.67 / 59.06 | 36.77 | 16.16 | 14.96 |
| 10 | Combined PRs | 256 | 128 | 54.59 / 58.95 | 37.31 | 18.10 | 15.00 |
| 11 | Merged runtime | 256 | 8 | 54.12 / 63.79 | 37.32 | 9.90 | 7.81 |
| 12 | Combined PRs | 256 | 8 | 54.28 / 60.78 | 37.04 | 9.76 | 7.72 |

The two measured source subjects are the merged runtime tree a19dacd632b25858d16155ab56d85928f1818a2f and the locally composed PR 47 and PR 48 tree b760632c3e5698fda7a040a9da3500a9777db7dd. Each measured cohort starts with eight recorded warmups and has 128 measured operations. Both initial history lengths are included. The 256-object, eight-event case was repeated in reverse source order. The two smoke cases establish setup and exactness. [Protocol and full receipts](evidence/file-journal207/archive-index.json)

The complete timer includes decoding, preparation, durable commit with retained recovery data, and reply delivery through file and directory synchronization. A separate observer captured all eight complete original observations and compared each with ordinary InMemory execution. Across the campaign, 7,442 exact non-timing file comparisons and 1,364 complete observation pairs matched the frozen original products. All 12 fresh-process recoveries returned the exact reply without appending. The archive includes raw phases, memory sampling and cumulative totals after 1, 8, 32 and 128 operations. [Original expectation and run evidence](evidence/file-journal207/archive-index.json)

The host restarted during preparation. The prior volatile build and unpublished scripts were lost. The executed build uses the same published benchmark harness, restored from exact Git archive members, and rebuilds both source trees with their pinned release settings and Cargo lockfiles. The first sparse checkout omitted embedded fixtures and failed. The repeated build used the tracked fixtures from each tested tree. The 120 model inputs match the recorded harness bindings, and the two executables use the same verified allocator and shared-library closure. The reports preserve the first compiler log. The first smoke comparison flagged an extra restart contract file omitted from the earlier smoke manifest. The same file matched the separately published original byte for byte. The adjusted audit checks both bindings. The controller then stopped after successful smoke checks and resumed the campaign after independently validating both durable checkpoints. [Build and restoration evidence](evidence/file-journal207/archive-index.json)

The release contract requires 50 ms p50 and 100 ms p95. This diagnostic uses early exact source subjects and the local guest stack, with the specified allocator. Complete release qualification still requires the final supported release profile, intended device and power-loss validation, remaining lifecycle cases, and all required whole-source relations. [Current release audit](status-206-current-release-audit.md) · [Frozen acceptance contract](inputs/performance.json)
