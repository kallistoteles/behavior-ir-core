# Stage 328 — Operator construction exports to Lean

An isolated extraction of the production operator-construction routine produced six Lean export files after its two operand conversions were expressed as direct Rust loops. The candidate matched 52 complete reference observations, including 16 admitted cases and 32 evaluations or replays. The Core suite on the same candidate recorded 568 passes and two ignored cases. The full Lean function module still fails to elaborate. [Evidence index](evidence/constructor-export328/archive-index.json)

| Scope | Input | Result |
| --- | --- | --- |
| Whole module admission | Stage 317 Rust with the first compiler guard correction | Same 22 primary diagnostic keys as the stock compiler. The constructor failure moved to shared-projector expansion. |
| Isolated `finish_operator` | Stage 324 Rust tree `3a5713d429de2a52feacbe493f137715fce5d9ae`, first guard trial | Strict export produced all six files. Lean accepted both type modules and the external function signatures. |
| Isolated `finish_operator` | Exact Stage 317 Rust, shared-projector diagnostic and guarded compilers | The diagnostic identified a retained loan on an unrelated projection. Restricting the assertion to the selected projection reached a new context-matching failure in `InterpMatchCtxs.ml:240`. Both compilers reproduced the field and operand controls byte for byte. |
| Native module admission | Stage 327 Rust tree `10f5341becd09fd012ae4ffcf366ca0e0099b749` | Both binaries produced identical complete outputs in 46 candidate-argument, 202 admission and 512 dependency graph cases. |
| Whole module admission | Stage 327 Rust, first guard trial | 17 primary diagnostics remain after seven disappear and two appear. The new families are nested borrows in the all-candidate predicate and an unexpected value in the pretty-printer. Export emits no files. |
| Lean elaboration | Stage 324 generated source with four type names qualified | Four application-type mismatches disappear. The SHA typenum dictionary mismatch and the empty environment passed to the numeric promotion closure still prevent elaboration. |

The scope keeps the existing diagnostic renderer `type_error` opaque. The Lean elaboration trial changed only four tokens in the emitted file to refer to Lean's root `Unit` and `Bool` types. The original exporter output, changed lines and both compiler receipts are archived. The small patch confirms name resolution as the cause of those four diagnostics. The unrelated-projection compiler guard remains an experimental translator change.

The exported operator body is a concrete input for proving `finish_operator` once the remaining dependencies elaborate. The isolated renderer premise and complete admission correspondence remain open. The next tool checks are root qualification in the emitter, numeric promotion's generated closure and isolation of the digest dependency. All results are bound to their listed Rust trees and the two compiler builds. [Archive verification](evidence/constructor-export328/verify_packet.py) · [Readiness ledger](readiness.md)
