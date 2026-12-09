# Complete transition comparison for the Journal reuse candidate

At 256 objects, the Journal candidate reduced median resident transition latency by 6.72 ms with an 8-step starting history and 6.07 ms with a 128-step starting history. The median remained 11.85 and 14.07 ms over the 50 ms target on tmpfs. Both p95s were below 100 ms in this diagnostic. Both independently built releases matched the archived transition products. The hosted repository and consumer checks passed on the exact Journal source tree. [Paired receipt](evidence/endpoint154/matrix.json.gz) · [Hosted qualification](evidence/endpoint154/hosted.json)

## Scope and method

The clean revision is `1cdf9fab7eca2e875fbcd97a9a14f1e48109ebe1`. The Journal revision is `e8b6336e6a6c54238265d2ec698d32f86b949722`. Each release was compiled independently with pinned compiler and dependency inputs, optimization level 3, 16 codegen units and overflow checks enabled. The harness and model inputs are shared. Its output and temporary files were confined to an owned tmpfs directory. This uses the same Xeon X5670 host as Stage 145, with one logical CPU and a different filesystem. The frozen ext4 acceptance workload, hardware and thresholds remain in force. [Resource profile](inputs/endpoint154/paired-profile.json) · [Build identities](evidence/endpoint154/paired-build.json.gz) · [Stage 145 ext4 run](status-145-frozen-ext4-diagnostic.md)

Each cell contains eight warmups and 128 measured alternating `finish` and `activate` operations per arm. Every operation changes one entity. The measured interval starts before invocation decoding and includes preparation, commit with recovery, and delivery with the file and directory flushes. Ordinary reference execution, the full observation audit and gzip retention are timed separately. The two arms alternate which runs first across cells. Each cell has one run per arm. [Runner](inputs/endpoint154/run_pair.py)

## Resident transition times

Both p50 and p95 use nearest rank. Values are in milliseconds. Product file counts are per workload.

| Objects | Initial history steps | Clean p50 / p95 | Journal p50 / p95 | Exact files |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 9.73 / 10.88 | 9.76 / 10.85 | 692 |
| 256 | 8 | 68.57 / 72.18 | 61.85 / 67.70 | 692 |
| 2 | 128 | 9.78 / 10.18 | 9.60 / 10.75 | 812 |
| 256 | 128 | 70.13 / 77.74 | 64.07 / 69.54 | 812 |

The two-object cases stay close on this host. At 256 objects, the difference is concentrated in commit with recovery and delivery. Preparation remains near 24 ms. Phase figures are medians from separate distributions.

| Initial history steps | Prepare, ms | Commit with recovery, ms | Delivery, ms | Establishment, s | Fresh-process restart, s |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 24.38 → 24.43 | 41.15 → 35.54 | 2.73 → 1.54 | 1.39 → 1.43 | 25.84 → 25.23 |
| 128 | 24.80 → 25.14 | 42.56 → 37.00 | 2.73 → 1.65 | 20.82 → 20.52 | 47.76 → 45.98 |

Restart reads the history at the end of each run, which includes the 136 new operations. The receipt includes separate history acquisition and the 1, 8, 32 and 128 operation amortization series. Sampled process memory includes the reference and the observation audit on the same process, so it measures the harness footprint. The sampled owned storage peak was 508.4 MiB against a 720 MiB ceiling. [Per-cell evidence](evidence/endpoint154/) · [Raw result recheck](evidence/endpoint154/independent.json)

## Exact observations, restart and native checks

The comparison covers 1,024 measured operations and 64 warmups across both release binaries. Each operation matches all eight complete original observations. The runners compare all 3,008 files byte for byte across the two binaries and verify their sizes and SHA-256 digests against the archived Stage 145 products. Both releases recover each cell's exact response and history from a fresh process without appending an event. The separate smoke test matches 22 additional files. The initial local source staging omitted eight compiled-in fixtures and two Models metadata variables. The staged build restores the Git-pinned fixtures and the original metadata for both arms. [Setup and recovery evidence](evidence/endpoint154/build-setup.json) · [Smoke receipt](evidence/endpoint154/smoke-pair.json)

The existing hosted Gate job completed all 13 checks with 2,000 Rust pass occurrences and 34 preexisting ignored occurrences. The separate consumer job recorded 143 passes. The PR merge-check commit has the same Git tree as the measured Journal source. [Hosted run](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48416890929) · [Draft PR](https://github.com/kallistoteles/behavior-ir-core/pull/41)

The physical ext4 qualification, full invalidation and recovery matrix, actual-source P1–P8 correspondence, and independent final release reproduction remain open. The production-readiness ledger remains at **15 of 52 tasks complete**. [Readiness ledger](readiness.md)
