# Checkpoint051 — materialized-value normalization

**The complete current native gate passes. The candidate preserves all 420 original non-timing endpoint files in the frozen comparison, but its 196.1/236.8 ms diagnostic p50/p95 still misses the 50/100 ms target. This isolated optimization is insufficient for the required Core architecture.** Production readiness remains open, with 15/37 tasks closed.

## Measured result

Both cohorts use the unchanged endpoint/LD8 source, pinned release flags, 256 objects, initial history 8, eight warmups and 128 measured operations. The baseline deliberately reuses the complete normal050 executable; the candidate is newly built from the validated 1,630-input source table. Their executable SHA256 values are respectively `6d32c3d31be8ab8a446067ec88ca36bb5f0e280e9d6cdc815d2fec6b7204dbea` and `33fc94832fc87be4023d41600094f02a3a287afa9209f09dd31efe343ea87b94`.

| Diagnostic measurement | Baseline | Candidate |
|---|---:|---:|
| Complete endpoint p50 |208.792ms|196.100ms|
| Complete endpoint p95 |246.634ms|236.837ms|
| Prepare p50 |51.385ms|44.321ms|
| Commit with recovery p50 |132.855ms|131.696ms|
| Delivery p50 |23.107ms|21.584ms|
| Establishment at history 8, one observation |2.631s|2.129s|
| Actual fresh-process recovery at history144, one observation |43.487s|36.454s|

These are empirical quantiles from separate cohorts, not established product latency distributions or a controlled causal estimate. The observed complete-endpoint differences are 12.692 ms/6.08% at p50 and 9.797 ms/3.97% at p95. Component quantiles come from different observations and must not be added. Setup, reference/audit work and fresh-process recovery are separate intervals. The raw results also retain establishment plus the first 1/8/32/128 native operations; they do not complete the required lifecycle/invalidation/memory matrix.

All420 non-timing original files are byte-identical across the two distinct executables, including original responses, journal records, support, history/endpoint data and restart products. Both actual cold restarts return the exact original response without appending. Each operation also compares against the original Store route, and final exported states match. [The complete comparison](evidence/value-normalization-endpoint-cost-001.json) retains all timings and file identities; [the prospective plan](inputs/value-normalization-endpoint-plan-001.json) records the exact boundary and explicit baseline-build reuse.

The existing diagnostic excludes full original-eight materialization and external Safety certification. Passing its original-file comparisons is not all-language equivalence, P1–P8, a complete product operation or production acceptance.

## Implementation

Governance-candidate construction now accepts an already materialized JSON value. `DecisionRecord::from_value` and `GovernanceCandidate::from_value` share the original structural validation bodies with their existing text constructors. The Store's existing scoped candidate memo uses this route.

A bounded 64-level predicate reuses only shallow values with canonical integer representations, unique existing map keys and valid strings. Other numbers/deeper values use exactly the old text codec, retaining numeric/depth rejection and error construction. Raw text entrypoints retain strict lexical decoding. The source frame establishes literal preservation of the original record constructor's structural body and all 07/08 validators; candidate validation differs only at the named nested constructor call. This is a source fact, not a general Rust/serde/compiler/heap refinement proof.

The change affects six existing native files and adds three test files. The extra Store normalization counter is compiled only for tests with validation-work. It measures entry to the actual normalization computation, separately from record text parsing and host-request decoding. No other previous native input bytes change. LegacySync remains the default; original format/trust/finality contracts are retained.

## Validation and controls

[Current native quality017](evidence/current-native-quality-017.json) checks complete canonical041: all 13 stages, 1,987 Rust pass occurrences, 42 Python checks, 258 Rust result groups, 34 preexisting ignored occurrences, 1,630 source inputs, actual CLI/consumer executable identities, complete logs and strict process/source closure. Counts span repeated feature/default suites and are not unique-test counts. A subsequent quality/catalogue/codec check passes.

Five focused value-normalization tests pass, including complete07/08 record/candidate/error/command-bag comparisons and exact numeric/depth behavior. All 55 scoped incremental-validation tests pass. The actual Store regression observes zero strict text decodes after the host request is decoded. The genuine old-route work control fails at the expected record reparse. An actually weakened float predicate compiles and fails two semantic tests before exact source restoration. The initial malformed test import is retained as a compilation failure and is not counted as a semantic control.

Canonical038 and040 remain WallLimit-incomplete, respectively after 1,043 and 1,844 passing occurrences. Canonical039 remains a real failure of two old text-parse-count assertions. Corrected assertions count actual normalization and retain cache isolation/invalidation/eviction and complete semantic comparisons; the fresh canonical041 then passes all stages. No failed attempt is promoted.

Initial and test-counter follow-up reviews each report zero Standards findings and zero Spec findings. [The initial review](evidence/value-normalization-review-001.json) covers c112 → c132; [the follow-up](evidence/value-normalization-counter-review-001.json) covers c132 → 3b04. Native bytes remain unchanged thereafter. The refreshed catalogue covers 71 selected Rust source files, 19 schemas and 15 interface/semantic families; it is a syntax inventory, not compiled call-closure or executed per-construct coverage.

## Retention and resources

The [standard manifest](evidence/value-normalization-pilot-001/manifest.json.gz) maps 706 paths to 635 complete payloads in a 3,560,048-byte tar/xz archive, SHA256 `4a134f58514e4e4d57fa223958d952300187d5d5e09ceaa2ee3137e38f1d264c`. Fifteen baseline project/executable paths explicitly reuse their complete members in the already published 050 archive; every imported payload is rechecked against that archive and its Git-pinned manifest. The package retains the actual candidate, build logs, source/float-control frames, all original endpoint/timing/restart products, controls, current catalogue and failed/successful receipts. Reproducible library caches and SDKs are excluded. This is not whole historical source-to-binary attestation.

Phase31 extends cumulative admission by 7,200 seconds to 244,800 while preserving the original goal/UTC/monotonic/boot/repair identity, exact predecessor and every per-run/resource cap. A real missing-selector red and six passing chain/clock/forgery/budget/default/expiry controls are retained. The plan's allocation label changes prospectively before either cohort; its case, executable baseline, native manifest, methods and flags stay fixed.

Qualified lossless preservation creates publication headroom within the existing 160 MiB evidence cap: four obsolete published source tables free 716,371 bytes; two batches of published record transports free 2,400,957 and 2,442,997 bytes; two complete closed library caches free 23,611,250 bytes. The baseline's 422 raw root files are reclaimed only after complete verified standard-tar/xz preservation. Exact original paths, modes, complete bytes/hashes and restoration mappings remain in [ARCHIVE.md](evidence/ARCHIVE.md). Restore old raw paths before historical raw-only consumers; current package entries are excluded from the final preservation.

## Decision and remaining work

Keep this bounded optimization as a validated native increment. It does not justify treating repeated text parsing as the main remaining solution: commit with recovery still has a 131.7 ms component p50. The next performance investigation should address the ownership, reconstruction and publication of the same complete acceptance products, preserving actual integrity/error checks and original bytes. Checkpoint050's inclusive timers locate candidate areas; they are not disjoint removable costs.

Complete actual-source P1–P8/Safety, generic language/normalization/reference/reuse correspondence, full observations/performance/lifecycle and independent deployment/release qualification remain required. The full production goal is unchanged. No task checkbox or production-ready claim is promoted.

The [final source/package check](evidence/value-normalization-final-fence-001.json) rechecks all1,630 native inputs against the compiled Git parent, all635 public archive payloads and all706 original source/product paths after publication. Its supervised run closes0 with unchanged source and empty owned trees/groups. Final pack/publish/fence receipts remain separate complete evidence.
