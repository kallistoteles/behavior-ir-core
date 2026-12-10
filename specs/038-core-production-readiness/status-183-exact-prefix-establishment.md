# Stage 183 — Exact history establishment

PR 44 refused an independently expected tip from a different valid branch with the same state and position. The snapshot check still refused the branch when the direct tip comparisons were weakened. A second compiled control also substituted the offered snapshot basis and incorrectly returned Ready. The later continuation check refused to proceed in that control, and neither branch gained an event. [Independent audit](evidence/prefix183/audit.json) · [Native fork probes](evidence/prefix183/native.json)

## Scope of the source-bound checks

The proof checks the origin-to-tip path. The range loop visits every position through the expected endpoint, verifies the exact parent state and previous event identity, and binds the reconstructed tip to the full canonical endpoint. A behavior replay can defer some integrity failures while working out correct diagnostics. Successful replay still requires every per-event check and successful data integrity. The separate legacy audit looks up required migration evidence by the exact derived event identity and compares the verification and authorization summaries. [Exact Rust subject](evidence/prefix183/source.json) · [Source lowering](evidence/prefix183/lowering.json)

Sixteen fresh Lean roots check the chain, successful replay, independent origin and current tip, and the archive lookup. Independent expected types and examples check empty-history origin validation, equal-state forks, wrong parent links and the wrong legacy evidence key. The two false-claim controls reject a substituted snapshot basis and a broken previous-event link. [Kernel results](evidence/prefix183/proof.json)

The lowering checks the complete entry and range control flow and the ordering of required behavior-replay checks. The proof assumes exact event acquisition, digest and archive validation, successful historical behavior reproduction, and the native snapshot-verification relation at their respective calls. Complete P7 and whole-source semantic and representation correspondence remain open. Session verifies the supplied expected history against its store. Global latest-head authority is a separate product contract. [Correspondence requirements](contracts/correspondence.md)

## Performed native checks

| Candidate suite | Active passes |
| --- | ---: |
| Command replay | 3 |
| Data and Behavior replay | 6 |
| Migration store | 13 |

The replay stress test keeps its pre-existing ignored status. The three fork probes use the same legal branches and independently expected origin. They link three distinct Store libraries.

| Subject | Establishment result |
| --- | --- |
| Exact PR 44 | `SESSION_HISTORY_MISMATCH` from the exact tip comparison |
| Tip comparisons use state and position | `HISTORY_MISMATCH` from the exact snapshot check |
| Tip comparisons use state and position and snapshot uses the offered branch | Ready, followed by `SESSION_HISTORY_MOVED` on continuation |

The first state-only control failed the unchanged regression's expected diagnostic. It still refused the fork through snapshot validation. The separate probes identified both refusal paths and isolated the conditions that allow the offered-tip control to return Ready. The archive retains that controller result and the exact code of both controls. [Reproduction archive](evidence/prefix183/archive-index.json)

PR 44 remains the qualification candidate. The readiness ledger records 15 completed tasks out of 52. Full production acceptance and physical qualification remain open. [Readiness ledger](readiness.md)
