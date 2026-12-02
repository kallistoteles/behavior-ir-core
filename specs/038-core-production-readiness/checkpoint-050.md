# Checkpoint050 — current-source endpoint locality diagnosis

**The current release build still misses the100ms diagnostic budget. The suspected full-population `versions_for` pass is absent from ordinary action transitions. Bundle construction, recovery reconstruction, complete event copies and durable publication are the next measured targets.** No production computation changes in this increment. Full production readiness remains open, with15/37 tasks closed.

## Fresh reproduction

Both executables are newly compiled from actual native sources under the existing pinned release flags. The normal executable uses the exact1,627 inputs of current quality016; its SHA256 is `6d32c3d31be8ab8a446067ec88ca36bb5f0e280e9d6cdc815d2fec6b7204dbea`. The profiling executable includes reversible timing insertions in11 actual native files. Full old/new bytes and modes,35 timers, three Session contexts and an exact inverse frame are retained. The complete original source table is restored after the closed profiling build and before measurement.

The [prospective plan](inputs/endpoint-locality-diagnosis-001.json) preserves the earlier256-object/history8 fixture, timestamp, finish/activate sequence and complete endpoint boundary. Each cohort has zero warmups and two operations. The normal operations take205.013ms and197.722ms; the explicit100ms budget command returns1. Both complete original comparisons pass. These two observations establish a reproduced miss, not new p50/p95 or a whole-product result. Checkpoint037 remains the latest128-operation distribution.

## What actually executes

Inclusive instrumented wall time per operation, averaged over the two observations:

| Context / area | Calls per operation | Average |
|---|---:|---:|
| Prepare total |1|47.238ms|
| Prepare: bundle construction |1|28.532ms|
| Prepare: closed decision-record parsing |1|8.590ms|
| Prepare: Memory record copies |7|7.103ms|
| Prepare: prepared evaluation |1|3.208ms|
| Commit with recovery total |1|144.011ms|
| Commit: two physical publications together |2|54.300ms|
| Commit: recovery capture |1|24.981ms|
| Commit: invocation replay |1|16.414ms|
| Commit: history construction/checks |4|13.499ms|
| Commit: Memory record copies |10|8.162ms|
| Delivery total |1|33.114ms|

Rows nest and overlap; they must not be added as disjoint costs or interpreted as removable time. Timer/collector and host scheduling overhead are present. [The complete comparison](evidence/endpoint-locality-cost-001.json) includes all raw endpoint observations and trace rows, including explicit zero counts.

`versions_for`, `validate_snapshot_full` and `Memory::keys_at` have zero calls in all three measured Session contexts. `versions_for` appears in the separately classified setup/reference/audit work. Its inspected callers are snapshot export and migration preparation. This refutes the proposed explanation for the ordinary action interval; it does not prove that every other operation is local or that full observations require no population-dependent work.

Journal refresh averages0.356ms during prepare and0.333ms during commit. Memory head copying averages0.019ms and0.029ms respectively. Their repeated call counts alone therefore do not support batching them as the main fix in this run. MuHash insertion/removal during commit each occurs once per operation, rather than a complete population rebuild.

## Next implementation decision

Investigate the encode/decode and reconstruction boundaries used to construct the governance candidate and retain the original response. Bundle construction currently enters the closed decision-record parser from an already materialized JSON value; recovery also reconstructs and compares the complete original response. A candidate optimization must preserve the strict lexical/number/depth/error contracts, all command occurrences, complete original bytes and exact history/authority checks. Avoiding serialization is a hypothesis, not a measured saving or an accepted bypass.

Complete immutable event copies are another measured cost. The previous unchanged-head shortcut was rejected by actual integrity/error-order tests in checkpoint021; those tests remain required. This diagnosis authorizes no skipped required read, weaker authority, removed persistence barrier, new evidence format or trust/finality change.

## Validation and retention

All18 non-timing original files are byte-identical across the two executables. Both actual cold restarts return the exact original response without appending. Every accepted run closes with unchanged source and empty owned trees/groups; the budget failure remains a real failure. The final source/catalog/application fence rechecks all1,627 native filesystem/HEAD identities,181 catalog references, and the normal application/probe library identities. Thirteen existing inverse-frame/restoration/closure/trace helper tests pass. Canonical037/quality016 remains the applicable native gate; no new full native suite is claimed for a timing-only executable.

The [standard compressed manifest](evidence/endpoint-locality-pilot-001/manifest.json.gz) maps213 paths to147 complete payloads in a3,402,268-byte tar/xz archive, SHA256 `c9e417974dc1ed6d95c7cf4afb99c781f90f7f80cb3a88c8cbddc8f501bc8c53`. Every member and original path/mode is verified. It retains both complete projects and executables, original outputs/restarts, source frames, controls and precursor outcomes. Unchanged normal native sources are pinned to the published1cd11e79 revision and exact source table. Later final-check receipts remain separate complete evidence.

Phase29 preserves the original cumulative clock and extends only admission by7,200seconds to230,400. The genuine missing-selector red precedes six passing controls; two intervening ArtifactGrowthLimit attempts never start their child and remain failed. Per-run and resource caps are unchanged.

Qualified preservation frees5,402,485 evidence bytes through standard gzip of explicit obsolete published records, and44,763,566 cache bytes through complete gzip preservation of four closed release libraries. Full roundtrip/Git identities, modes and restoration mappings remain in [ARCHIVE.md](evidence/ARCHIVE.md). Current quality015/016 and the new instrumented manifest stay raw. The initial cleanup preparation error and both publication-headroom refusals are retained; publication starts only after sufficient space exists. No protected parameter artifact, unique MIR, SDK, native source or normal application is reclaimed.

Actual-source P1–P8/Safety, complete language and observations, full performance/lifecycle and independent release remain required. No task checkbox or production-ready claim is promoted.
