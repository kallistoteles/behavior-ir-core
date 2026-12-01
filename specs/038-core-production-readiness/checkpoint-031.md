# Checkpoint031 — resident reproduction and pure candidate normalization

Production remains open. The final candidate passes the complete unchanged native quality gate and improves the frozen one-cell diagnostic. Its latency still misses the100ms target. Full native correspondence/P1–P8, remaining operation integration, complete original-eight/Safety-inclusive costs and independent release reproduction remain required.

## Measured result

The worker, LD8 program, hardware/security settings and measurement boundaries are unchanged:256 objects/128 Parent-Child pairs, history8,8 warmups and128 measured operations; release opt3 and one CPU. Each complete measured operation includes decoding, actual Session.prepare, commit_with_recovery and fsynced response delivery. Reference/audit costs remain separately recorded. These separately timed cohorts are diagnostic, not causal isolation or established product latency quantiles.

| Candidate | p50 ms | p95 ms | Complete compared files |
|---|---:|---:|---:|
|031 — prior invocation/history-hash reuse|336.762|370.104|420 identical|
|032 — additionally retain resident response reproduction|346.585|372.466|420 identical|
|033 — additionally reuse pure candidate normalization|223.390|256.253|420 identical|

The resident reproduction change alone shows **no total latency improvement**. That result is preserved. Candidate033 observes35.5% lower p50 and31.2% lower p95 against032. Independent restart reproduces the exact result without appending another event. Median prepare/commit/delivery intervals are52.309/150.090/22.029ms; component medians are not additive latency quantiles.

The worker still explicitly excludes full original-eight/Safety observations. This is not a complete-product performance pass. See [the complete result index](evidence/candidate-reuse-001.json), [the retained032 result](evidence/recovery-pilot032-001.json) and the original frozen plan in inputs/performance-baseline-001.json.

## Why the implementation changed

The actual Session recovery-publication red exposed1778 unrelated validations and256 snapshot rows per commit. Exact private checked work can now pass through the existing strict replay/profile/envelope/full-result and detached-diagnostic checks. Store additionally checks the full parent HistoryRef and complete source/profile. Changed source, request or private epoch uses ordinary replay. New/restarted consumers still perform independent full replay.

Although the semantic counters become zero, repeated parsing and normalization remain. An isolated actual-source instrumentation build identifies eight governance normalizations costing about125ms inclusive per commit in each of two operations. Nested record hashes overlap this work: these are not disjoint timing buckets or a latency distribution. All17 non-timing diagnostic products match the original executable.

The final Store-owned memo retains at most two successful pure normalization results, each within a1MiB combined encoded input/output budget. A hit requires complete equal candidate content after the original format/history/state/store prechecks. Failed, oversized, missing or poisoned entries take the original route. Separate Stores cannot warm each other's memo; nested synchronous scopes restore their predecessor. The memo establishes no current-state, validity, authorization, acceptance or durability authority.

Two actual Journal transitions reduce structural record parses10→2 and document hashes19→11 per commit, preserving all ten actual backend record reads and complete invocation/diagnostic/response/event/support/history/post-state products against full reference execution. No new dependency, wire format, trust/finality contract or crypto backend is introduced. See [recovery reuse](contracts/recovery-work-reuse.md) and [candidate reuse](contracts/candidate-reuse.md).

## Validation and retained evidence

Core's complete validation-work library suite passes42 tests. Store's incremental suite passes55 with five existing ignores, and Store all-target/all-feature Clippy passes. Genuine semantic/work-counter reds, compile failures, the invalid-origin-history test-fixture failure and its correction remain distinguishable; no failed attempt becomes a pass.

[Canonical026](evidence/current-native-quality-008.json) passes all13 unchanged scripts/gates.sh stages:1953 Rust pass occurrences,0 failures,34 preexisting ignores and252 result groups. Both Python suites pass:11+31=42 tests. Earlier summary indexes counted the final31-test suite; their original logs also retain the separate11-test suite. All1623 exact native inputs are rechecked after complete tree/group closure, with no killed leftovers. Wall time is1687.192seconds including source recording/closure. Canonical025 remains historical for the previous runtime.

The refreshed inventory covers70 Rust files and19 schemas; omission, corruption and current-source checks pass. Both endpoint cohorts, isolated timing sources, actual distinct executables, all products and failed-control captures are retained in the standard tar/xz archive under evidence/recovery-pilots-001/. Its standard gzip JSON manifest has an exact restoration record in evidence/cleanup090-manifest.json. [All nine scoped source versions](evidence/recovery-source-versions-001/index.json) are checked against retained complete input lists; the early wrapper version is accepted only at its independently recorded byte count/SHA256.

Phase14 preserves the original cumulative clock and existing resource limits. Qualified duplicate sharing and lossless compaction reclaim about12.05MB; original bytes, failed outcomes, restoration metadata and protected anchors remain. No protected parameter artifact or unique failed MIR is accessed. No main merge or deployment occurs. No broad production task checkbox is promoted by this checkpoint.
