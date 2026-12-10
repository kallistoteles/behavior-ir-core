# Stage 180 — Historical field and reference indexes

The exact PR 44 candidate passed all 45 conformance cases on both Memory and Journal. Changing only the two index reads to include the removal position made the field and reference conformance cases fail on both backends. Lean checked 16 roots for the interval updates, including exact field lookup after a revision and preservation of historical reads. [Native results](evidence/index180/native.json) · [Kernel results](evidence/index180/proof.json)

## Historical reads and current updates

The implementation stores an inclusive start and an exclusive end for each entry in the field and reverse-reference indexes. A field update closes the old entry in place and appends the new entry. The current field-to-offset mapping continues to point to the exact open entry, even when several entities share the same bucket. A removed field or a change to an unindexed compound value closes the old scalar entry without opening a new one. Earlier positions still return the values in effect at those positions. [Native source](evidence/index180/source.json) · [Source lowering](evidence/index180/lowering.json)

Reverse-reference updates select the first still-open entry for the exact source and field under a target. If the accepted reference delta maintains one open entry for that identity, closing it removes precisely that edge at the update position and preserves the earlier observations. The same field and reference checks apply to live cache updates and reconstruction through the Stage 179 replay path. [Cache and replay](status-179-journal-cache-and-replay.md)

The lowering checks the actual current and control readers, including the boundary operators, and recognizes seven whole native update or lookup bodies. The mathematical relation uses abstract exact owner and scalar keys and a sequence model for each native vector. It assumes the map and key representation, the correspondence of the previous field value with its locator, well-formed timestamps, and legal reference deltas. Independent expected types and concrete fixtures check two shared-bucket owners, a changed scalar, a removed field, and a closed reference at its boundary. Two Lean controls reject the inclusive-end reader. The remaining P5 work includes whole-store representation, legal initialization and support recovery composition, and physical qualification. [Kernel and control receipt](evidence/index180/proof.json)

## Native discrimination

| Backend | Exact candidate | Inclusive-end control |
| --- | ---: | --- |
| Memory | 45 of 45 | 43 of 45 |
| Journal | 45 of 45 | 43 of 45 |

The changed field lookup still returned the old personnel number at position 7, while a scan of the actual historical content returned no matching entity. The changed reference lookup left a removed reference visible and reported a dangling reference that the original code correctly avoided. The first controller interrupted the Journal control while its storage sampler raced deletion of an owned test directory. A bounded rescan handled that case, and the same two linked executables then completed all four runs. The archive records the controller failure, the source recognition adjustment and the proof development checks. [Independent audit](evidence/index180/audit.json) · [Reproduction archive](evidence/index180/archive-index.json)

The checked production source stays at the exact PR 44 tree. The 52-task production ledger remains at 15 complete. The physical release gate and whole-source correspondence remain open. [Combined candidate](https://github.com/kallistoteles/behavior-ir-core/pull/44) · [Readiness ledger](readiness.md)
