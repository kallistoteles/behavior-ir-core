# Checkpoint075 — one decoded record, exact originals, complete Native QA

Core is not production ready. Removing a redundant record decode preserves every original output in the frozen resident experiment, and the complete current-source Native gate passes. The large-population latency targets remain missed; the measured differences are mixed rather than a general speedup.

The only Native change since4917d55b450437ab7e0d99ee743eb690f2933f31 is `crates/behavior-core/src/record.rs` (SHA256 `4eb3cda3d6ae796da15573210533e77be565816c6c8e0a1037df4afaf6fcae50`). Current0.8 decoding now moves already decoded common fields into the unchanged common validator instead of cloning/retagging the whole JSON and decoding0.7 again. Current-profile and child checks still precede common validation. Exhaustive field patterns force an explicit decision when the record schema changes. The common semantic validator body is byte-identical to the previous implementation. There is no new cache, public API, identity domain, evidence policy or trust/finality contract.

## Measured result

Milliseconds; nearest rank over all128 measured operations after eight recorded warmups in each cell. Old/new runs were separately timed on the pinned host/filesystem, with different source-bound binaries. These are diagnostic observations, not causal estimates or population latency guarantees.

| Objects | Initial history |074 product p50 / p95 |075 product p50 / p95 |075 product + timed audit p50 / p95 |075 establishment |075 cold recovery |
| --- | --- | --- | --- | --- | --- | --- |
|2|8|31.5 /84.2|30.1 /48.9|103.0 /136.1|70.0|1308.5|
|256|8|169.8 /205.6|159.8 /187.4|372.9 /419.5|1712.8|33665.3|
|2|128|26.5 /47.9|30.6 /41.5|103.8 /116.0|1067.6|2341.2|
|256|128|162.4 /173.9|157.7 /176.3|376.8 /398.3|26339.1|58816.9|

Both large cells fail50/100ms. The long-history large-cell p95 and the small long-history p50 increased. At256 objects median preparation remains about30–31ms, commit with recovery111–112ms, and actual durable delivery17–19ms. These phase medians do not sum to a median operation and are not causal isolation.

Recovery occurs after136 additional operations, at144/264 records. Establishment is at the initial8/128-record prefix. Onboarding/recovery costs are separate from resident operation costs. The two-operation smoke case is excluded from the four-cell target assessment.

## Exact behavior and validation

All512 measured operations,32 warmups and two smoke operations compare the eight complete original products with independent ordinary InMemory execution. The original Safety snapshot validator uses unchanged105 source/config files at8c0849fb82343ddf5a4dd99b5070ee985f8ebff0. This is runtime comparison, not a static Safety certificate.

All3,030 non-timing original files (193,035,683 bytes) additionally match074 byte for byte, including journals, recovery support, responses and both sets of complete observations. Only `result.json` and `restart-result.json` timing reports are excluded. Five real new-process retries return the exact original response without append. All128 samples per cell remain; none was replaced or dropped.

The actual repeated-decode regression first failed on the old algorithm (one legacy decode versus expected zero). The final source passes all45 Core library tests, including malformed/common/child error precedence and128 generated comparison cases. [Quality020](evidence/current-native-quality-020.json) binds all1,631 Native inputs to canonical052: all13 unchanged stages,1,996 Rust pass occurrences across259 groups, zero failures,34 preexisting ignored occurrences and42 Python checks. Package-only codegen-units17 preserves the protected historical library; semantic compiler flags and physical/per-run limits are unchanged. Canonical047–051 remain incomplete CacheGrowthLimit attempts.

Full mathematical correspondence between this Rust implementation and the independent model remains required. Byte-identical validator code, ownership reasoning, tests and independent review do not close P1–P8.

## Complete evidence and timing scope

[Derived result](evidence/complete-original-endpoint-075.json) retains all warmup/measured rows, actual contiguous1/8/32/128-operation sums, resource scopes and restart outcomes. [Archive index](evidence/complete-original-endpoint-075/index.json) maps3,343 files to2,345 complete payloads in a1,224,508-byte standard tar/xz archive. Full observation JSON is stored losslessly; pinned standard gzip level1/mtime0 recreates each original encoding exactly. Other files retain complete raw bytes. The executable remains private with its frozen source/build/hash evidence.

The [public-only check](evidence/complete-original-public-validation-075.json) reconstructs every original encoding and rechecks every pair, state/history fact, quantile and restart outcome. Its supervised run closes0 with unchanged source and an empty tree/group. Publication syncs all four public files, the package directory and its parent before success; the [performed barriers](evidence/record-publication-barriers-075.json) resolve the review finding.

Product time includes request decode through preparation, durable recovery support, exact-parent publication and actual reply write/flush/file+directory barriers/close, including diagnostic commit-argument cloning. Timed audit includes independent state/Safety, comparisons, gzip retention and associated barriers. Reference execution is timed separately. Loop preamble, ledger assembly and final result retention remain outside named per-operation intervals; whole process wall is retained. Product plus timed audit must not be described as all performed work.

## Review, storage and remaining work

[Two-axis independent review](review-075.md) distinguishes Standards and Spec findings and their resolution. A real missing preservation barrier was reproduced and fixed before reclaiming further test caches. Thirteen prior archives containing388 complete originals (3,175,325,448 decoded bytes) were revalidated and synced; an incorrect legacy “incomplete” label was explicitly corrected. Every original failure remains failed.

Closed caches were retained as complete standard gzip with reconstruction metadata before unlinking raw copies. Eight superseded published input tables and four failed QA receipts likewise retain complete private originals and public gzip; restore them before historical raw-only consumers.195 identical immutable published monitor copies now share one inode, preserving every raw path/byte/mode/owner and reclaiming9,767,900 unique payload bytes. Restore independent copies and recorded timestamps before mutation or timestamp-sensitive historical consumers. No protected parameter artifact was accessed; the historical library and protected MIR remain untouched.

Phase49 extends only cumulative eligibility by7200 seconds, preserving the original clock/boot/repair chain and all physical/per-run limits; genuine absent-selector red and six green controls are retained. The [current readiness matrix](current-readiness-075.md) remains open. All15 completed and37 open tasks retain their status. Whole language/admission/execution/native correspondence, fault/invalidation/all-work lifecycle, latency fixes and fresh independent release reproduction are still required. This checkpoint publishes progress rather than a production release.
