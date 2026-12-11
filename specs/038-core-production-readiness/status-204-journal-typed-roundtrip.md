# Stage 204 — Exact typed Journal round-trip

The ordinary Journal writer now checks that its closed reader reconstructs the exact transition record and head before publication. PR 47 is open against the research runtime branch at the time of this report. [PR 47](https://github.com/kallistoteles/behavior-ir-core/pull/47) · [Qualified source](https://github.com/kallistoteles/behavior-ir-core/tree/28a17486a3750456ec0a9f018c8ef0e536b295f7) · [Audit](evidence/journal-typed-roundtrip204/audit.json)

## Failure and repair

On the runtime tree merged by PR 46, the typed Backend could receive a transition whose optional authorization context explicitly held JSON null. It acknowledged the transition, but a fresh reader decoded the field as absent and rejected the resulting event and head identity. The regression reproduces the failure against 395c6fc2296cce60b85f1c0f28ec9577437c5292 and passes with the repair. It checks refusal before bytes become authoritative and then successfully publishes and reopens the valid product.

The ordinary writer encodes the entry once and passes those bytes to the existing publication routine. Before opening a staging file, its callback uses the same closed type and decoder as the reader and compares both the record and head. The repair uses the existing Journal file format and publication ordering. [Two-file candidate diff](https://github.com/kallistoteles/behavior-ir-core/pull/47/files) · [Native receipts](evidence/journal-typed-roundtrip204/archive-index.json)

## Validation

| Check | Result |
| --- | --- |
| Store unit suite | 99 passed with five pre-existing ignored diagnostics |
| Journal integration suite | 24 passed on tmpfs and 24 on local ext4 |
| Journal process interruption suite | Nine tests passed both with and without tracing on local ext4 |
| Trace reconciliation | The parent observed statuses matching 72 forced exits and four injected error exits |
| Source-bound Lean checks | Five roots and their independently stated types passed and reproduced in a fresh directory, with a rejected head-only comparison control |
| Hosted repository gates | All 13 gate stages passed, with 2,006 Rust test pass occurrences and 34 ignored occurrences |
| Hosted consumer | 143 test pass occurrences |

The hosted run used synthetic merge a64200b5981ce989194224307c3bbd9de73c33bd, which has the identical tree 74467c2019ac6c27789e0b6be8a9e79c64786548. The scoped Lean argument composes exact decode of the writer's byte buffer with the earlier staging model's durable-byte property. It relies on native equality and the established physical assumptions that publication preserves those bytes and the reader sees them. The 72 process exits exercise that boundary on this guest's ext4 and virtio stack. Production-device flush and power-loss qualification, native correspondence for the other publication routes, and complete P5 remain open. Production acceptance and latency qualification remain open. [Hosted run](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48757111125) · [Journal contract](contracts/journal.md) · [Readiness ledger](readiness.md)

Local workspace preparation reclaimed 37,683,200 bytes from two verified, closed duplicate executables. The retained original and the reclaimed file bindings are recorded in the archive. [Evidence index](evidence/journal-typed-roundtrip204/archive-index.json)
