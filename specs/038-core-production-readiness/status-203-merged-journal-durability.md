# Stage 203 — Journal durability on the merged research candidate

The release tree merged in PR 46 passed the existing Linux Journal interruption matrix and a new cross-process writer matrix on local ext4. The merged tree `a19dacd632b25858d16155ab56d85928f1818a2f` equals the draft tree qualified in Stage 202. The run exercises the file Journal used by that candidate. [Merged source](https://github.com/kallistoteles/behavior-ir-core/tree/395c6fc2296cce60b85f1c0f28ec9577437c5292) · [Independent audit](evidence/merged-durability203/audit.json)

## Process recovery and competing writers

All nine Journal cases passed in both an untraced run and a separately traced run. The trace independently matches 72 forced exits and four injected error returns to the corresponding child statuses observed by the parent. The existing assertion suites cover all nine publication boundaries for creation, ordinary transition, action support and transition, and migration support and transition in both history formats. The fresh Store unit suite passed 99 tests with five pre-existing ignored diagnostics. [Native receipts and trace](evidence/merged-durability203/archive-index.json)

| Cross-process race | Performed pairs | Observed outcome |
| --- | ---: | --- |
| Two equivalent initializers | 2 | Both returned the same complete creation. |
| Two different initializers | 2 | One creation succeeded and the other returned a creation conflict. |
| Two conflicting commits at the same observed parent | 2 | One event was accepted and the other returned a state conflict. |

Both independently launched writers signaled readiness before either could attempt its operation. The fresh-process reader matched the winning in-memory reference for genesis, origin and head, any published transition and the original and current account versions. The audit checks each actual publication file, both launch orders, and the absence of an extra event. [Writer-race driver and products](evidence/merged-durability203/archive-index.json)

## Source-bound repository checks

| Scoped check | Fresh kernel roots |
| --- | ---: |
| Exclusive staging ownership, synchronization order and read barriers | 12 |
| Locked refresh, complete commit-product guard and cache application | 14 |
| Historical field and reference intervals | 16 |
| Atomic initialization and exact creation retry | 17 |
| Durable support, reconciliation and publication composition | 29 |

All 88 scoped roots passed with their existing expected types and negative controls. The index recognizer now checks the new replay accessor's exact forwarding body separately from the field-index query. The support recognizer includes the Stage 202 exact v2 source guard and binds it to the retained guard evidence for the same Rust body. The earlier recognizer failures, initial missing compile fixture and missing Python runtime binding are retained alongside the completed runs. [Source bindings and proof receipts](evidence/merged-durability203/archive-index.json)

## Deployment scope

The observed guest uses Linux 6.18.55 x86_64, ext4 `data=ordered` with barriers enabled, and a virtio disk reporting write-back cache. The test operation roots were private and synced before each test, then closed and removed after the exact receipts were retained. Native locking and real process interruption were exercised on this guest setup. Qualification of the underlying storage device and its flush behavior through a power loss still requires the intended deployment stack. Complete P5 also needs the native representation and serialization correspondence across initialization, indexes and publication. [Journal contract](contracts/journal.md) · [Readiness ledger](readiness.md)
