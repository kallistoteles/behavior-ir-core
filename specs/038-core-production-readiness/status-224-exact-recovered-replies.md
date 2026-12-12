# Stage 224 — Exact response bytes across recovery

This check binds the response paths to the guarded Journal runtime at `92376ff45bd1af663613ea731f96867998e3df04`. The runtime sources are unchanged. The source audit identifies where an invocation's original serialized response is retained, where a recovered response must equal it byte for byte, and where the same immutable record is serialized for delivery. Migration sessions retain canonical text including one trailing line feed and deliver the exact retained form. All four routes share two delivery helpers whose write must succeed before the flush, and whose flush must succeed before the delivery status advances. [Scope and results](evidence/exact-recovered-replies224/audit.json) · [Evidence and proof sources](evidence/exact-recovered-replies224/archive-index.json)

| Check | Result |
| --- | --- |
| New action-recovery process | 1 exact original response |
| New membership-recovery process | 3 exact original responses, including two noncommitting observations |
| Leading space inside the stored response | Action and noncommitting recovery each refused before reply output, with journal bytes preserved |
| Migration tests on the same runtime tree | 4 passed, including accepted and refused recovery and delivery failure controls |
| Scoped Lean check | 6 theorems checked and a separate consumer module compiled from source |
| Negative controls on the audited Rust text and Lean model | 6 source audit rejections and 2 proof failures |

Both native byte controls changed only the stored observation string in a disposable copy. The altered string parsed to the same JSON value. The original cases and refusals preserved all journal names and bytes after process exit. The migration tests cover the existing v1 and v2 routes, compare the complete expected response including its line feed, and check acceptance and history. Their first sandbox attempt omitted required fixtures. The result above uses four selected tests with the exact fixture mounted read-only.

The Lean result composes the prior typed-document equality theorem with a byte-level guard and the acknowledgments of write and flush. Its premises include the typed codec agreement from Stage 218, the same deterministic encoding of an immutable replay record, and successful completion of the other actual recovery checks. A failed sink may have kept a prefix. A sink acknowledgment represents the contract of the supplied writer. The source audit checks the named Rust paths and their order. The Lean model does not verify general Rust execution, whole-observation semantics, arbitrary sinks or physical power-loss behavior. [Journal guard](status-218-exact-journal-document-guard.md) · [Delivery authority](status-184-session-delivery.md)

The resident criterion remains p95 ≤ 65 ms per frozen cell. Stage 221 passes all five measured cohorts on guest ext4 and reaches a maximum p95 of 62.10 ms. Complete actual-source correspondence and physical deployment qualification remain open. [Resident timings](status-221-guarded-journal-resident-latency.md)
