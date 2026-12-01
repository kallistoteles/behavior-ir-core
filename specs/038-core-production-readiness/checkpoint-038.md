# Checkpoint038 — actual phase and persistence-cost diagnosis

**Result: the remaining endpoint cost has substantial storage and non-storage components. Another hash-only optimization would address a limited measured area.** This is a two-operation diagnosis, not a product latency distribution, new production implementation or release approval. The full goal remains active with 10 of 37 task checkboxes complete.

## Method and exact restoration

The [frozen phase plan](inputs/phase-profile-001.json) temporarily inserts timing into eight actual native source files, then builds a distinct executable under the existing release profile. Complete before/after bytes and modes are saved, and reversing the insertions reproduces each whole original file. After normal build completion and process/source qualification, all eight files are restored before measurements. The complete 1,627-input published source table is rechecked, as are the declared normal application identities.

The normal executable is the preserved checkpoint037 build. The instrumented executable is explicitly bound to its different compiled source; the normal sources present during measurement are not represented as its build inputs. Neither additional timing APIs nor instrumentation remain in product source.

Both fresh cohorts use the unchanged 256-object/history8 workload with zero warmups and two operations, finish then activate. Every one of the eighteen non-timing original files matches, and both actual cold restarts return the exact original response without appending. [The comparison](evidence/phase-profile-cost-001.json) preserves all observations and identities.

## Native phase observations

Inclusive wall time averaged over those two instrumented operations:

| Actual context | Average |
|---|---:|
| Prepare | 41.218 ms |
| Commit with recovery | 135.204 ms |
| Delivery | 39.310 ms |

Inside commit, measured areas include Store commit at72.197ms, both physical publications together at51.625ms, and original-provenance lookup/capture at23.362ms per operation. **Those areas overlap and must not be added.** Captured hash, canonicalization and program-encoding areas account for smaller parts; their counts and complete values remain in the comparison. Initialization, history establishment, reference and audits are separately classified as `other`.

These are instrumented wall durations with collector overhead. They are not CPU times, causal savings, lower bounds or product p50/p95. They do not replace checkpoint037's separately timed128-operation cohorts.

## Actual persistence barriers

The [second frozen plan](inputs/phase-profile-io-001.json) launches the same profiling executable as a new owned child under the locked strace binary. It captures file synchronization and rename calls with descriptor paths. Temporary-file sync is linked to its subsequent destination; the next directory sync belongs to that same publication. Operation IDs0/1, event positions9/10 and response files0/1 distinguish the measured operations from startup/history/control work.

Across two traced operations:

| Role | File syncs | Directory syncs | Reported wall time |
|---|---:|---:|---:|
| Original recovery support | 2 | 2 | 31.067 ms |
| Transition publication | 2 | 2 | 57.674 ms |
| Delivered response | 2 | 2 | 99.580 ms |

The measured operations therefore use twelve synchronization calls, six per operation. Their reported total188.321ms is approximately38% of the493.894ms measured endpoint sum in that same traced run. The complete trace has40 syncs and13 renames; remaining calls are explicitly `other`. **No barrier is removed or reordered.** The trace has microsecond reporting precision and adds overhead. Its remaining time includes other work, scheduling and tracing; it is not a CPU estimate or an architecture lower bound.

The traced cohort also matches all eighteen original files and passes actual cold recovery without append. [Raw traces, unique timing/log/command data and the exact archive mapping](evidence/phase-profile-io-001/index.json) are retained. The eighteen identical original payloads and modes already exist in the verified standard archive; their new paths and directory modes are mapped explicitly.

## Controls, review and retention

Two fresh-context review axes found no Spec defect. Standards review found nondeterministic evidence filename order and missing deterministic unit coverage. Executed controller versions were preserved before correction. A genuine ordering red records twelve passing tests and one failure; the corrected helpers and controllers pass all thirteen tests. They exercise unexpected source/mode/backup refusal, exact and ambiguous inverse frames, closure gates, source-input scope, actual trace attribution, missing/failed calls, foreign/traversal paths and filename permutations. The initial missing-helper import remains a separate API failure.

The [review recheck](evidence/phase-profile-review-001.md) reports zero current findings on both axes. [Independent replay using the tested helpers](evidence/phase-profile-tested-replay-001.json) reproduces the original raw trace and inverse frame exactly and derives a sorted filename projection. Original observation indices and their executed controller identities remain unchanged. The [unsorted red helper](evidence/phase-profile-controller-sources-001/phase_profile_logic-order-red.py) is also retained in full.

The standard archive contains124 file mappings and79 unique payloads, with5,133,936 archive bytes; every payload and original mode is verified. [All fourteen new run input tables](evidence/phase-profile-sources-001/index.json) have complete retained native source bytes. Phase20 prospectively adds7,200seconds to the cumulative engineering allocation, preserving its original clocks and predecessor chain; six discriminating controls pass. Compute, memory, evidence, temporary and free-space limits remain unchanged.

## Production implication

[The result index](evidence/phase-profile-001.json) binds the measurements, original controller versions, controls and restored source. Canonical032/native quality014 still applies to the exactly unchanged normal source and applications. A new complete native gate is not claimed for the diagnostic executable.

The next change should be justified by the observed cost: establish which retained-data reconstruction/copying and physical publication work can be avoided while preserving complete original values, fresh evidence, authority and durability. Faster hashing alone cannot be treated as the full solution. New storage protocols or representations require their own explicit contracts and correctness evidence; this diagnosis selects neither.

Complete native/P1–P8/Safety, all-language comparisons, full original-eight/performance/lifecycle and independent release remain open. No task checkbox or production-readiness claim is promoted.
