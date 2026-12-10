# Stage 189 — Index written versions during migration replay

Draft PR 46 reduced median data replay by **16.7–17.9%** for the large migration on isolated tmpfs. The baseline and indexed builds produced byte-identical complete native products in all five pairs. PR 45 remains the qualification candidate. [Draft PR 46](https://github.com/kallistoteles/behavior-ir-core/pull/46) · [Independent results](evidence/migration-index189/audit.json)

## Data replay timings

| Fixture | Order | PR 45 | Indexed |
| --- | --- | ---: | ---: |
| 16 changed fixture rows, v1 | PR 45 first | 5.81 ms | 5.74 ms |
| 16 changed fixture rows, v2 | PR 45 first | 19.48 ms | 20.23 ms |
| 512 changed fixture rows, v2 | PR 45 first | 518.77 ms | 509.07 ms |
| 4,096 changed fixture rows, v2 | Indexed first | 4.838 s | 3.972 s |
| 4,096 changed fixture rows, v2 | PR 45 first | 4.848 s | 4.040 s |

Each fixture also contains two other entities. Each arm ran a fresh native process with an in-memory backend. The two small timings are single observations. The other timings are medians of three data replays per process. The interval excludes preparing and committing the original migration and serializing its published products. Behavior replay also returned the same report. [Frozen controller, timing rows and complete migration products](evidence/migration-index189/archive-index.json)

## Exact reconstruction

The original v2 data replay scanned the recorded version list for every entity in the parent state. The candidate builds one borrowed-key index. Each lookup returns the first matching version or the original entity when no version was written. It compares the ordered key domain and still validates every recorded version in event order. This removes the quadratic search for migrations where most entities change. [Runtime patch](evidence/migration-index189/indexed.patch)

The original reads, writes, report, versions, head and replay reports matched exactly. An independent verifier rebuilt the candidate observations and recomputed the genesis, event, new entity content and state hashes, including the MuHash state from the complete target population. The v2 fixture records a field that goes from absent to explicitly null even though both encoded values are null. A compiled control that flattens field presence before comparing rejected the valid migration. [Source binding](evidence/migration-index189/lowering.json) · [Independent archive audit](evidence/migration-index189/audit.json)

Fourteen fresh Lean roots check first-match selection, absent-key fallback, ordered key-domain equality, missing versus explicit null and exact prior-schema anchoring. The local migration and recovery suites passed 28 tests. The new regression exercises two successive v2 migrations, a refused narrowing before backfill, and both full and intermediate-prefix replay. It checks the complete preceding schema including its original introducing event. [Kernel results](evidence/migration-index189/proof.json) · [Migration regression](evidence/migration-index189/regression.patch)

These checks cover the scoped migration projection and its existing validation gates. Generic migration semantics, complete P7 composition and physical release qualification remain open. [Readiness ledger](readiness.md)
