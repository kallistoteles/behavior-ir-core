# Checkpoint 076 — exact replay reuse, performance target still missed

**Core is not production ready.** The borrowed-replay candidate passes final-source Native QA and preserves the complete original products in the frozen LD8 experiment. It does not demonstrate a useful total speedup over 075. Both 256-object cases still miss the 50 ms p50 / 100 ms p95 target.

## Measured result

Milliseconds; nearest-rank statistics over 128 measured operations after eight warmups per cell. These separate source-bound runs are diagnostic observations, not causal estimates or general population latency guarantees.

| Objects | Initial history | 075 p50 / p95 | 076 p50 / p95 | Target met |
| --- | --- | --- | --- | --- |
| 2 | 8 | 30.141 / 48.874 | 30.386 / 65.141 | Yes |
| 256 | 8 | 159.773 / 187.354 | 161.694 / 197.001 | No |
| 2 | 128 | 30.626 / 41.498 | 30.183 / 48.514 | Yes |
| 256 | 128 | 157.674 / 176.287 | 157.376 / 176.439 | No |

At 256 objects/history 8, separate phase medians remain about 30 ms for preparation, 111 ms for commit with recovery, and 19 ms for durable delivery. These medians neither sum to a median operation nor isolate causality. The next performance step is to locate the remaining commit/recovery and materialization costs in the current implementation.

## What changed and what was checked

Native subject `a11f79827cc6223e367090b0ddf55fb0de2c3fe4d528c2bf1fdbc1317ef7efbe` binds 1,631 inputs. Five Native files change against `5809d079702e6dbd8d11cda5aa33d6df078b6828`: canonical.rs, invocation.rs, invocation/replay.rs, record.rs and behavior-store/src/store.rs.

Internal replay borrows decoded JSON only when the existing conservative 64-level canonical-value predicate allows it. Other values use the original serialized-text fallback, preserving numeric/depth rejection and exact errors. Public string replay remains strict. Existing profile, header, source, parent, request, provider and complete-result checks remain. The replay body differs only by two borrow adjustments; the prior codec predicate and common validator are byte-identical.

[Quality 021](evidence/current-native-quality-021.json) binds final source to canonical-056: all 13 gates, 1,998 Rust pass occurrences across 259 result groups, 42 Python checks, 150 public items, and 1,631 rechecked Native inputs. Earlier focused greens are explicitly pre-final. Clippy, cache-limit, wall-limit and setup failures retain their original meanings. The genuine nested-decoder red is borrowed076-red002.

All 512 measured operations, 32 warmups and two smoke operations match eight complete original products against ordinary InMemory execution. All 3,030 non-timing original files also match 075 byte for byte. Five actual new-process restarts return the exact response without append. No measured sample was dropped or replaced. Original Safety validation uses 105 unchanged source/configuration files at `8c0849fb82343ddf5a4dd99b5070ee985f8ebff0`; this is performed comparison, not a general Safety proof.

## Evidence and limits

The [complete result](evidence/complete-original-endpoint-076.json), [archive index](evidence/complete-original-endpoint-076/index.json) and [public-only validation](evidence/complete-original-public-validation-076.json) retain timing rows, contiguous 1/8/32/128-operation sums, resources and actual recovery results. The archive maps 3,450 files to 2,421 complete payloads: 1,670,752 encoded bytes, SHA256 `bf25fa73fe31f1d070524eae040ffc5ac3e389ca907be424f948f5a214601521`. Full original gzip encodings reconstruct exactly under the pinned level-1/mtime-0 codec. The executable remains private with source/build/hash evidence.

The provisional public checker accepted well-formed metadata substitutions. Genuine red tests exposed this; the repaired checker binds typed published JSON to the archived result, cross-checks cohort/restart records and recomputes quantiles. Its three controls and final public-only validation passed. [Binding evidence](evidence/public-binding076-result001.json) preserves the source and outcomes.

Product time includes decode, preparation, durable recovery support, exact-parent commit and actual reply write/flush/file-and-directory barriers/close, including diagnostic commit-argument cloning. Independent state/Safety, original comparison and retention work are separately timed as audit; reference execution is separately timed. Loop preamble and final retention remain outside named per-operation intervals. Product plus timed audit is not all performed work.

## Review, custody and publication

[Review 076](review-076.md) separates read-only AI source review from performed checks. Inventory controls use name-first traversal; synthetic tests exposed and verified repair of the old protected-name classification defect. Setup failures remain distinguished from genuine reds.

Publication review also found fail-fast restoration and a temporary-file permission interruption window. The repaired controller attempts every restore, records a durable retry journal, creates private temporary files atomically with mode 0600, and supports partial-file recovery. [Four restoration controls](evidence/publication-restoration076-result001.json) pass. [Four isolated index controls](evidence/publication-index076-result002.json) cover owned updates, preservation of unrelated entries, insufficient space, restoration budget and concurrent-index refusal.

Two publication attempts stopped safely: the inherited fixed reserve assertion failed before any unlink; a later restored-space guard stopped before replacing the real index, and all 186 temporary originals were restored. The retry verifies the preceding research index, reuses existing Git blobs, bounds new packing, privately derives the exact next real index, measures changed tree storage at pinned compression, and requires the actual Git tree to equal the measured root. Physical resource caps and the data reserve are unchanged.

Historical evidence remains complete. The two closed 074/075 archive checkout copies were retired only after full reconstruction, exact private-copy verification and equality with immutable published Git originals; their index, manifest and reports remain. [Restoration mappings](evidence/closed-checkout-archives076-plan.json) and adjacent RESTORE.md files identify the complete originals. Current 076 retains its full archive. Other cache reclamation keeps full transports and restoration maps. Original opaque index backups, the earliest raw staging backup, protected libraries, MIR and parameter artifacts remain untouched; opaque index contents are never published.

## Remaining production work

The [readiness matrix](current-readiness-076.md) retains the full original scope: actual-source P1–P8 correspondence, complete language/action/profile coverage, admission/authority integration, full lifecycle and interruption/concurrent-writer qualification, complete cost accounting, and fresh independent release reproduction. Static review, narrow theorems and fragment comparisons do not close these requirements.

All 15 completed and 37 open tasks remain unchanged. No deployment, main merge, new trust/finality contract or whole-product completion is activated.
