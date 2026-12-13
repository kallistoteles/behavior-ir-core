# Verified dependency graph on the integrated release

This release variant replaces only `crates/behavior-core/src/admit/graph.rs` with the exact source checked in [Stage 536](status-536-cycle-completeness.md). It starts at the integrated release `ae316a7ae4d1e1a6d19cdbce369498aabdff9095`. The resulting tree is `4e4d08f01c3e906771434fac7e30c6c6325212ba`. All 1,683 preceding tracked inputs were checked against their Git blobs. The staged graph patch reproduces the one-file change from the pinned release. [Patch](evidence/release-graph537/graph-source.patch)

Extraction from the exact variant matches 30 checked graph definitions and all three emitted type and library boundary files. A fresh Lean kernel accepted all ten graph proof roots and rejected the wrong-theorem control. The graph proof retains the same explicit representation, collection and formatting laws. This variant binds the existing proof to the release-compatible source without requiring a second proof of the older iterator implementation.

The locked release build matches the prior integrated release byte for byte on all 65,536 four-vertex graph cases. Another 1,752 complete public admission observations match the frozen references across 14 matrices. These observations cover all four-vertex directed graphs and the selected wider admission cases. [Evidence verifier](evidence/release-graph537/verify_packet.py)

The canonical gates and resident campaign for this exact tree are separate qualification work. The initial gate attempt was stopped during the debug build before its storage limit. The reproducible cache was reclaimed after closure, and the run was restarted with the previous release profile. The 65 ms p95 requirement remains applicable to the changed tree. Whole-Core correspondence and target storage qualification remain open. [Production-readiness assessment](readiness.md)

## Exact-tree guest results

All 13 canonical gates passed on the graph variant, including 1,797 workspace tests and 143 external consumer tests. All 3,721 frozen products and 682 complete observation pairs matched. All 6 fresh-process restarts recovered the original response without appending.

The graph variant met **p95 ≤ 65 ms in 2 of 5 resident cohorts** on the ext4 guest. Each measured cohort includes 128 operations after eight warmups. The interval ends after durable commit and performed response delivery.

| Workload | Prior release p95 (ms) | Graph variant p95 (ms) | Variant result |
| --- | ---: | ---: | --- |
| 02-n2-h8-candidate | 24.28 | 34.13 | Pass |
| 03-n256-h8-candidate | 58.78 | 72.51 | Miss |
| 04-n2-h128-candidate | 29.21 | 44.38 | Pass |
| 05-n256-h128-candidate | 57.52 | 80.22 | Miss |
| 06-n256-h8-candidate | 58.67 | 68.95 | Miss |

Across the separate campaigns, the slowest end-to-end operations had longer commit-with-recovery times on the graph variant. The measured preparation phase stayed close to the prior campaign. Tail-phase values describe the same operations selected by their total duration. An interleaved comparison of both binaries is queued to diagnose the difference. [Exact measured comparison](evidence/graph-release-qualification538/preliminary-latency-comparison.json)

The latency gate remains open for the graph variant. The lifecycle controls, reproducible packages, and the 16 exact-prefix recovery cases have separate qualification receipts.
