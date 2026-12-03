# Reuse the prepared invocation replay value

Core now reproduces an invocation directly from its privately owned, already decoded Json. It no longer retains and reparses a second text representation. Full module/hash/profile/representation binding, explicit headers, semantic reconstruction, nested replay, diagnostics, evidence requests and complete record/identity comparison remain. No public API, format, dependency, authority or publication-barrier change. The [ownership contract](contracts/prepared-replay-reuse.md) states the constructor-reachability argument and its limits.

## Source and correctness checks

The actual isolated resolution-refusal regression fails with one repeated strict decode before the change, then passes with zero after preparation. Six focused controls and32 captured replay/evidence tests pass. [Independent Standards and Spec reviews](evidence/prepared-replay-review067001.md) find no material issue.

Canonical045 reaches its unchanged WallLimit after1047 reported passing occurrences and no reported test failure; it is incomplete. The unchanged cached canonical046 passes all13 stages,1992 Rust pass occurrences,42 Python checks and150 public items. The [quality019 record](evidence/current-native-quality-019.json) verifies all1631 Native inputs, the exact two-source delta, genuine red/focused/captured source bindings, source-after integrity and empty tree/group with no stop or killed leftovers. These are native validation results, not full Rust/Lean P1–P8 refinement.

## Fresh endpoint comparison

Both separately timed cohorts use the unchanged Session/Journal caller,256 objects, history8,8 warmups,128 measured operations and locked release flags/tools. Candidate build evidence includes actual Core compilation and a distinct frozen executable.

| Diagnostic measured interval | Immutable-owner065 | Prepared replay067 |
|---|---:|---:|
| p50 |159.351ms|129.586ms|
| p95 |175.422ms|146.086ms|

Separate p50 intervals are prepare33.060→30.292ms, commit111.000→92.885ms and delivery16.430→6.204ms. These component quantiles are not additive. Delivery code is unchanged, so its substantial difference is a concrete reason not to attribute the entire observed reduction to decode reuse.

The separate cohort quantiles are18.68%/16.72% lower. This is diagnostic evidence, not controlled causal attribution, a population SLO estimate or a guarantee of the same improvement elsewhere. Historical065 measurements are not used as this comparison baseline.

[All420 original non-timing files match exactly](evidence/prepared-replay-endpoint-cost-067.json), including responses, journals and recovery support. Both real process restarts recover the original response without append. All422 baseline files, including timings and restart result, remain in a roundtrip-verified93,760-byte standard archive after reclaiming their77,028,520-byte duplicate raw root. The preservation manifest retains every file/directory and mode for exact restoration before raw-only consumers.

The separately measured native restart path takes35.391s for the baseline and34.717s for the candidate at history position144. These are one observation each, not latency distributions or a stronger independent-history assurance claim. Exact recovery does not establish fast recovery; this lifecycle cost remains substantial.

## Production status

The candidate still misses50/100ms. This endpoint excludes full original-eight materialization and external Safety certification; complete lifecycle/matrix, generic native normalization/reference/reuse and P1–P8/Safety, physical qualification and independent release remain required. The local private-owner argument does not discharge those obligations.15/37 tasks remain complete. This is an accepted native research increment, not a production-ready result. Publication/package verification is recorded separately.
