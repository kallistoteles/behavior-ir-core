# Stage 182 — Durable operation support and Session retry

The exact PR 44 candidate passed all 40 native recovery tests in the Session protocol, document and migration suites. The existing quarantine test rejected a compiled control that let a pending action retry after support publication had failed. Lean checked 29 new roots, including five that compose this support gate with the Stage 179 Journal publication model. [Native results](evidence/support182/native.json) · [Kernel results](evidence/support182/proof.json)

## The checked sequence

| Situation | Checked result |
| --- | --- |
| New action, migration or noncommitting response | Reserve the exact original under its operation ID and complete the storage barrier before exposing success |
| Same ID and same typed original | Complete the read barriers and reuse the exact original bytes without replacing the document |
| Same ID but a different payload or operation kind | Return an error and keep the original document |
| Failed support acknowledgment | Preserve the proposed original ID in the live Session and keep it quarantined. No dependent event attempt occurs |
| Failed acknowledgment after the event becomes visible | Retain the exact durable support and exact event. Discard the advisory cache and recover through verified history |
| Recovery after a later writer | An already accepted original can be delivered. An unaccepted original cannot rebase onto a different parent |
| Read or refusal recovered | Restore the original observation without an event or acceptance receipt |

The source lowering checks both storage methods, the common filename, closed typed wire layouts, read barriers, the support-to-commit order, the quarantine guards, and the final recovery dispatch for actions and migrations. An immutable support record conveys no acceptance by itself. The composition uses the exact current-subject check and assumes the captured original is bound to the corresponding complete Store commit product. It reuses the Stage 179 locked commit, cache and replay results from the same candidate. [Source binding](evidence/support182/source.json) · [Lowering receipt](evidence/support182/lowering.json) · [Composition inputs](evidence/support182/repo-binding.json)

The mathematical boundary assumes the disclosed filesystem semantics, exact typed decoding and provenance, validation of the expected prefix, and the existing Store idempotency outcome for a matched accepted event. These checks cover ordering and authority transfer under those premises. Full native representation, semantic and device correspondence and final production acceptance remain open. [Recovery contract](contracts/recovery.md) · [Stage 179 commit and replay](status-179-journal-cache-and-replay.md)

## Performed checks

| Native suite | Passed |
| --- | ---: |
| Session protocol | 22 |
| Session documents | 4 |
| Migration response | 14 |

The native control removes the frozen-state check from the action's retry guard. The original uncertain-support test passes on the exact candidate and fails at the premature retry in the control. Two independent Lean controls distinguish pre-publication failure from a visible support record whose acknowledgment was lost. Both enforce the same quarantine rule. [Independent audit](evidence/support182/audit.json)

Two early test links stopped before any test because the initial fixture selection omitted transitive Rust test modules. Both exact modules were bound to Git before the completed runs. The archive retains the failed links, proof development checks and the source of the native control. The signing test fixture is pinned by blob and restored separately from the candidate. [Reproduction archive](evidence/support182/archive-index.json)

PR 44 remains the qualification candidate. The ledger records 15 completed tasks out of 52. [Readiness ledger](readiness.md)
