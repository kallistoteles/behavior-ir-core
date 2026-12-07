# Status 130 — exact replay candidate and four frozen endpoint cases

2026-12-07 · Production-readiness assessment remains open. The staged candidate preserves the captured observations in all four action cases and misses the latency target in both 256-object cases. The task ledger remains at **15 complete and 37 open**.

## Replay candidate

When stored and replayed JSON are structurally equal, the candidate skips construction of the difference path. With the pinned serde_json implementation, equal leaves satisfy the original comparison, equal arrays have matching elements at every position, and equal objects have the same keys and equal values regardless of iteration order. Induction over a finite JSON value gives the same no-difference result. Every unequal pair uses the original ordered traversal and its first error. This source argument covers the transformation under the stated library semantics. Whole-source mathematical correspondence remains open.

The current 0.8 record path attempts the existing strict borrowed-value guard before calling the same structural record validation. Values outside the guard fall through to the original serialize/decode path. The historical paths retain their existing handling. The replay wrapper moves the checked JSON and diagnostic values out of the replay object, preserving the existing identity and authority checks.

Two source reviews found no exact-semantics or source-standard defect in the three staged Rust files. A separate compiled probe matched **218 comparator results and 172 ordinary replay results**, including exact values and diagnostics. Ordinary invocation replay on two retained 104 KB records took 22.036 → 15.636 ms and 22.112 → 15.802 ms in the alternating diagnostic probe. Each result uses seven rounds. This interval covers invocation replay in isolation. [Patch](inputs/replay130/replay130.patch) · [Native build receipt](evidence/replay130/native.json.gz)

## Complete endpoint

The build staged three Rust changes against the exact 1,631-file Native954 source closure. It verified 120 separate model files, used the existing LegacySync endpoint, and recovered the exact response after restart without appending history. A two-operation smoke run first matched its 22 non-timing files. The phase-83 bounded runner then measured the frozen cases on one logical CPU of the Xeon X5670 host, using ext4. Each case used 8 warmups and 128 measured operations.

| Objects | Initial history steps | Previous 079 p50 / p95, ms | Candidate p50 / p95, ms | Median commit including recovery, ms | Exact files |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 8 | 30.30 / 64.23 | 30.56 / 51.51 | 23.69 | 692 |
| 256 | 8 | 164.94 / 197.33 | 147.13 / 170.73 | 100.26 | 692 |
| 2 | 128 | 43.49 / 65.71 | 30.92 / 39.00 | 23.99 | 812 |
| 256 | 128 | 157.94 / 185.23 | 122.21 / 137.86 | 85.43 | 812 |

The endpoint interval includes decode, prepare, commit with recovery support, and reply delivery. The extra audit materialization and independent observation comparison were timed separately. With audit included, p95 was 123.60, 396.48, 120.41, and 358.54 ms in table order. The earlier 079 run was timed separately. The table therefore records a diagnostic comparison across runs. The isolated probe is the direct comparison of the replay code.

The 512 measured operations and 32 warmups produced 544 paired original-observation comparisons across the separate ordinary in-memory and journal paths. All **3,008 files (192,927,854 bytes)** matched the retained frozen products byte for byte. All four fresh-process restarts reproduced the original response with no appended history. Restart verification took 1.23, 28.28, 2.28, and 51.04 s in table order. Production source remains Native954. These cases cover the frozen action workload. Deployment qualification, wider lifecycle and correctness obligations, and independent release reproduction remain open. [Matrix receipt](evidence/replay130/matrix.json.gz)

For the 256-object cases, p50 needs a further 72–97 ms reduction and p95 needs 38–71 ms to reach the respective 50 and 100 ms targets. The commit interval alone has a median of 85–100 ms in these cases. Use the existing commit attribution before choosing further source work.

## Reproduction and follow-through

The measured controller is archived verbatim as [matrix130_executed.py](inputs/replay130/matrix130_executed.py). The corrected [matrix130.py](inputs/replay130/matrix130.py) changes the restoration path, which was separate from the benchmark. Review found that the original restore helper synced before updating metadata. The correction syncs after mode, ownership and timestamp changes, checks without altering access time, and then syncs the affected directories. The corrected helper restored and verified all 692 paths and 4,122,523 bytes for the 2-object, history-8 case, including mode, UID, GID and both timestamps. [Restoration receipt](evidence/replay130/n2-h8-restoration.json)

The exact seven build artifacts were archived and reread locally. The receipt binds their hashes and the private archive. The evidence directory also contains each cell's raw timing, restart, and original-file custody records. [Binary custody](evidence/replay130/binary-custody.json)

This checkpoint is suitable as the starting point for a new session. First identify the incoming Behavior IR model revision and compare its required behaviors and Safety properties with the 120-file model closure used here. That comparison determines which frozen cases carry forward and which cases need new expected observations.
