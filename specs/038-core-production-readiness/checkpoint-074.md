# Checkpoint074 — complete original products and four-cell costs

All four resident cohorts now compare every complete original product against separate ordinary InMemory execution. There are512 measured operations after32 recorded warmups, plus two smoke operations:546 exact complete-original pairs. The independent acceptance checks pass for every case. Five actual new-process recoveries return the exact original response without append. All1,631 native inputs remain exact quality019; no production Rust code, identity, trust/finality or evidence policy changed.

## Measured result

All values below are milliseconds. Per-cell p50/p95 are nearest-rank observations from all128 measured operations after eight recorded warmups. These are diagnostic samples on this pinned host/filesystem, not population latency guarantees.

| Population | Initial history | Product p50 / p95 | Product + timed audit p50 / p95 | Initial establishment | Cold recovery |
| --- | --- | --- | --- | --- | --- |
| 2 | 8 | 31.5 / 84.2 | 108.4 / 173.5 | 72.8 | 1417.6 |
| 256 | 8 | 169.8 / 205.6 | 397.5 / 451.3 | 1972.4 | 36440.8 |
| 2 | 128 | 26.5 / 47.9 | 93.3 / 118.8 | 1633.7 | 2471.8 |
| 256 | 128 | 162.4 / 173.9 | 379.3 / 402.6 | 28398.2 | 64287.2 |

Cold recovery occurs after136 further operations, at144 or264 records; it is not recovery at the table's initial history. Establishment is at the initial8/128-record prefix. The smoke case is excluded from quantiles and target assessment.

Both two-object cells meet the proposed product50/100ms thresholds in these observations. Both256-object cells fail. At256 objects, median preparation is about32ms, commit_with_recovery114–119ms, and actual durable delivery18ms. These phase medians do not sum to a median operation and are not causal isolation. Only one child changes each operation. History length has much less effect on resident operation than population; prefix establishment/recovery remains expensive. This does not establish a general asymptotic law.

## Exact behavior and source

The eight complete values are invocation, bundle, actual captured backend commit arguments, transition record, before/after full HistoryRef, actual complete post-state and the original Safety outcome representation. Actual post-state/Safety acquisition uses an independent Journal Store observer. Commit arguments are captured from the actual backend call; they are not synthesized from the proposed delta. The wrapper delegates record_shared and all other current reads to preserve the existing fast path. Original statuses come from unchanged behavior_models::safety::snapshot::validate_store_snapshot, not a local Boolean substitute.

The105 model source/config files match exact blobs at8c0849fb82343ddf5a4dd99b5070ee985f8ebff0. Offline/locked dependency transport points its public engine dependency at current production. Historical embedded release metadata remains historical; this creates no static Safety certificate or source theorem. The new acceptance test first failed on the old endpoint's explicitly incomplete observation scope, then passed against all five new cases. The native source, workload, complete harness files, locked build, observed release flags and executable hash are frozen before measurement.

## Timing limits

Product time runs from request decode through preparation, durable recovery support, exact-parent transition publication and actual reply write/flush/file+directory barriers/close. Complete diagnostic argument-copy overhead is included. Timed audit includes independent state/Safety, complete comparisons, gzip subprocesses and archival fsync; it must not be attributed wholly to Core evaluation. Reference execution and its full audit/retention are timed separately.

A small loop preamble (including reference parent acquisition), cross-check/ledger assembly and final result retention lie outside the named per-operation intervals. Whole-process wall is retained separately. Therefore product plus timed audit is not labelled all performed work. Complete all-work timing and finer retention accounting still need implementation. The same production binary is used in every cell: this is a complete-product diagnostic baseline, not a measured native optimization.

Raw contiguous1/8/32/128-operation sums, establishment and corresponding timed-audit sums are retained. They come from actual sequences, not subtraction of unrelated medians. Fault/invalidation/program/policy/profile/release-refusal lifecycle scenarios and independent release reproduction remain open. Memory records are sampled descendant observations; exact aggregate peaks are unavailable and are not claimed.

## Complete reviewable evidence

[Derived result](evidence/complete-original-endpoint-074.json) retains every measured/warmup row, lifecycle sums, resource scopes and exact restart outcomes. [Public archive index](evidence/complete-original-endpoint-074/index.json) maps3329 original files to2334 complete payloads. The standard tar/xz archive is1195404 bytes. Both actual/reference full products, journals, support, replies, source, model and build records are included; the executable remains private with its exact hash.

For observation gzip files, the archive stores the entire decoded original JSON. Re-encoding with the pinned standard gzip level1/mtime0 exactly recreates each original file; full byte/SHA roundtrip is checked for every such file. All other payloads retain exact raw bytes. The independent public-only checker streams/hashes every declared member, reconstructs all physical encodings and rechecks every full pair, phase/state/history facts, quantiles and five no-append outcomes without relying on private payloads. Its supervised run closes0 with unchanged source and an empty tree/group.

## Storage and remaining work

Two closed old endpoint cohorts (964 files,168,575,776 raw bytes) were reclaimed only after verifying their complete existing archive and every mapped original. Three published manifests were preserved as complete standard gzip with full private raw backups and exact committed blobs, recovering3,644,997 net bytes. Restoration is required before historical raw-only consumers; original bytes and failure meanings remain. The first temporary-cohort qualification attempt stopped before any deletion because historical receipt paths had already been compressed; the corrected qualifier decodes those complete receipts explicitly. A mistaken interpreter spelling in an unrelated version probe exited127 before launching Python. Neither failure counts as validation.

T030/T031/T048 receive partial evidence; no task checkbox closes. The complete workload harness, native mathematical P1–P8/Safety composition, latency fixes, required fault/invalidation/recovery qualification and independently reproduced production release remain required. Core is not production ready. The next performance implementation must preserve these complete products while addressing actual commit/recovery/delivery costs; a new proof backend is not introduced here.

Publication preparation first failed before raw relocation or index staging because Git could not map an existing packfile under a1GiB address limit. Its complete plan/index backup/controller are retained privately; real and alternate indexes and unrelated staging were checked unchanged. The retry uses the existing8GiB job cap. The full closed072 archive is now referenced by exact immutable Git object and complete private copy to reserve final Git-object headroom; restore it before historical raw-only consumers. This is retention, not deletion of its full original bytes.

Final074 verification detected a544,768-byte data-free reserve miss after new Git objects were written. Native inputs, owned paths, indexes, restoration and remote identity had already passed. The closed complete-original-replays011 archive was then retained as a complete synced/checked private copy plus exact immutable Git object, reclaiming1,319,040 bytes. Its new reference requires restoration before historical raw-only consumers. The miss is retained in postpublication-storage-074.json; it is not counted as a passing physical check. A small follow-up publishes this correction, followed by a fresh final resource observation.
