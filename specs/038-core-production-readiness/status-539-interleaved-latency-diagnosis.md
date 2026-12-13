# Interleaved latency diagnosis on the ext4 guest

The original integrated release and the verified graph variant were measured on the same guest and filesystem, interleaved in baseline–variant–variant–baseline order for each history size. The graph source file is the only source change between the tested trees. Each cohort retained 128 complete operations after eight warmups. Every compared original product and all eight observations matched the frozen references, and a fresh process recovered each run's original response without appending.

The original release met the 65 ms p95 threshold in **0 of 4** diagnostic cohorts. The graph variant met it in **0 of 4**. Both builds use the same timed recovery-support, transition-publication and response-delivery path. The graph traversal runs in admission before the resident measurement. This comparison concerns the measured resident workloads and the actual binaries on this guest.

| Objects 256, history cell | Build | p50 (ms) | p95 (ms) | Samples above 65 ms |
| --- | --- | ---: | ---: | ---: |
| n256-h8 | baseline | 60.65 | 89.61 | 39 |
| n256-h8 | candidate | 58.57 | 71.04 | 13 |
| n256-h8 | candidate | 59.49 | 73.74 | 20 |
| n256-h8 | baseline | 59.83 | 74.04 | 20 |
| n256-h128 | baseline | 58.45 | 77.26 | 21 |
| n256-h128 | candidate | 58.14 | 66.06 | 12 |
| n256-h128 | candidate | 58.11 | 69.62 | 13 |
| n256-h128 | baseline | 57.59 | 67.37 | 8 |

Across the eight cohorts, the median commit-with-recovery interval in the total-latency tail was 10.4–31.7 ms longer than in the other operations. The preparation medians for the same groups were within 0.32 ms. These comparisons use stages from the same operations selected by total latency.

The comparison is diagnostic. The [primary frozen campaign](status-538-verified-graph-release-qualification.md) remains the exact-tree guest qualification result. Measurements under the intended durable deployment still need to satisfy the original latency criterion.

## Diagnostic durability timings

Two traced operations per binary identify the product sync calls at the support record, the committed event and the response. The post-delivery observer reopens the Journal separately. Its syncs belong to the audit interval. The paired file and directory calls are checked against the exact paths and event identities. Product and recovery comparisons passed on the traced operations.

| Build | Operation | Traced complete (ms) | Commit syncs (ms) | Response syncs (ms) | Complete less those syncs (ms) |
| --- | --- | ---: | ---: | ---: | ---: |
| baseline | finish | 69.10 | 13.38 | 6.22 | 49.49 |
| baseline | activate | 69.18 | 13.69 | 6.16 | 49.34 |
| candidate | finish | 73.10 | 14.57 | 6.50 | 52.03 |
| candidate | activate | 71.89 | 13.88 | 7.39 | 50.62 |

The remainder includes evaluation, CPU work, other I/O and instrumentation effects. Use these traces to locate elapsed time. The p95 comparison uses the untraced runs.

[Independent evidence verifier](evidence/graph-latency-diagnosis539/verify_packet.py)
