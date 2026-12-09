# Exact resident reuse lowers the median by 2.4–7.3 ms

With 256 objects, the paired median fell from **62.12 to 54.86 ms** at eight starting steps and from **59.36 to 56.99 ms** at 128 steps. Both releases matched the same **1,526 retained files**, including all eight original observations and exact fresh-process recovery without an append. These trials ran on isolated tmpfs. The two large-workload medians still exceed the 50 ms target, and the prescribed ext4 qualification remains open. [Paired receipt](evidence/resident157/report.json.gz) · [Independent recheck](evidence/resident157/independent.json)

## Where the savings come from

| Starting history | Control p50/p95 | Candidate p50/p95 | Reconstruction median | Governance candidate work median |
| --- | ---: | ---: | ---: | ---: |
| 8 steps | 62.12/68.34 ms | 54.86/62.71 ms | 10.47 → 8.16 ms | 10.51 → 8.51 ms |
| 128 steps | 59.36/66.42 ms | 56.99/63.44 ms | 10.18 → 8.49 ms | 10.01 → 8.48 ms |

Each large cell uses one sequence per release, with eight warmups and 128 measured operations. The run order switches between the two cells. Both releases carry the same Store phase probes. The candidate adds a counter for successful identity reuse. The combined comparison measures the three changes together. [Run configuration](inputs/resident157/profile.json) · [Compiler and source bindings](evidence/resident157/build.json.gz)

Core reconstructs the inner decision, bindings and invocation envelope under its ordinary replay checks. On a freshly evaluated original with retained text, it assigns the original identifiers to the reconstructed frame and compares every field, including nested object and array order. An exact match reuses the original identifiers and text. A mismatch goes through the ordinary serializer and hashes. The caller still compares the complete result and detached diagnostics. The candidate exercised the equality path on all 136 operations in each large cell, including the warmups.

The governance candidate path now borrows a shallow, already strict JSON product for hashing and adds the one-object claim wrapper. Unusual depth or numeric forms use the original materialization and strict-claim path. The current record decoder uses the already measured borrowed serde path. Two retained governance claims and 74 edited inputs produced byte-identical results or errors across the releases. The native reuse control requires matching constructor provenance and checks that altered data version, altered decision, reordered trace and absent rendered provenance all select fallback. [Native controls](evidence/resident157/controls.json) · [Candidate source](https://github.com/kallistoteles/behavior-ir-core/commit/d5ef1b21930facc7d3f7917d541c579f4c55f7e1)

## Correctness scope and qualification

The Lean model proves that the recursive ordered comparison entails identical inner and outer structured values. Given the original constructor result, deterministic hashing and rendering then give the same identities and reply for the reconstructed values. The proof uses no collision-resistance premise. The separately checked audit rejects a changed observation and reordered fields. This establishes the modeled identity-reuse premise. Full native correspondence and composed P6 remain open. [Proof](inputs/resident157/ExactEnvelope.lean) · [Expected root and negative controls](inputs/resident157/ExactEnvelopeAudit.lean) · [Lean audit](evidence/resident157/model-audit.stdout)

The isolated exact-module encoder took **0.364 ms** at the median across 256 iterations and produced the same 6,457-byte wire value in every iteration. Per-transition call counts and any end-to-end benefit from removing repeated encoding remain unmeasured. [Encoder receipt](evidence/resident157/module-wire-receipt.json)

The refreshed inventory checks 180 bound inputs, including 71 Rust sources and 19 schemas, against the candidate and the retained research contracts. It preserves all 15 construct families, all eight observation labels and admitted versions 0.4–0.8. The omission controls pass. T016 and T047 still need per-construct result, error, identity and Safety comparisons with applicable root evidence. [Inventory summary](evidence/resident157/coverage-candidate-summary.json) · [Full inventory](evidence/resident157/coverage-candidate.json.gz)

The preceding candidate passed all 13 repository checks, with 2,000 Rust test passes and 34 ignored cases. Its separate consumer passed 143 cases. The new candidate is on draft PR #41. GitHub has generated a merge commit with the exact candidate tree, and the new repository gate is underway. [Previous CI](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48428025935) · [Candidate CI](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48432895922) · [Commit and job binding](evidence/resident157/hosted-status.json)

The exact ext4 endpoint, deployment qualification and full source-level proof criteria remain open. The production-readiness ledger is **15 of 52 tasks complete**. [Readiness ledger](readiness.md)
