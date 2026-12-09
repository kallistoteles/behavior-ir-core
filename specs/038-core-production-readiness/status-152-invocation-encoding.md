# Status 152 — exact invocation bytes and competing-writer recovery

2026-12-09 · The staged invocation encoder reuses bytes already produced for the invocation hash. In the isolated two-export comparison, it saves about **1.16 ms** on each of the two retained 256-object actions. A separate lifecycle probe exercises two Store handles at the same established parent and reconciles the result in a fresh process. The earlier evidence-projection revision passed both hosted jobs, recording 2,000 passing gate results, 34 ignored entries and no failures, plus all 143 external consumer tests. [Hosted run](https://github.com/kallistoteles/behavior-ir-core/actions/runs/48407133650) · [Job receipt](evidence/endpoint152/hosted-evidence-projection.json)

## Reuse the original invocation encoding

The evaluated invocation already renders its exact inner decision and all envelope fields for the domain-tagged hash. The change retains that string after inserting the derived `record_id` at the position of the actual field in the serializer's map order. Recovery support and response delivery can copy the retained bytes through the existing method. Refusals, decoded historical observations and invocations rebuilt with intent metadata use the ordinary codec. An evaluated record retains one shared response buffer while it lives. The two retained buffers are about 104 KB each. [Exact staged patch](inputs/endpoint152/invocation-encoding.patch) · [Source binding](evidence/endpoint152/invocation-encoding-git.json)

| Retained input | Old construction and two exports | Staged construction and two exports | Old two exports | Staged two exports |
| --- | ---: | ---: | ---: | ---: |
| Finish | 1.896 ms | 0.739 ms | 1.176 ms | 0.016 ms |
| Activate | 1.907 ms | 0.742 ms | 1.182 ms | 0.016 ms |

Each total is the median of the two measured intervals summed per iteration. The extracts use the exact before and after production methods and the pinned JSON and SHA dependencies. All 258 cases match their original result or error. Both retained cases match their original response bytes and identity. The comparison rejects an identity inserted at the wrong position, incorrect inner bytes, and stale bytes after metadata is attached. This measures the encoding work with a prebuilt envelope. Engine execution, Journal work and physical delivery are outside the timed interval. [Native source probe](evidence/endpoint152/invocation-encoding-probe.json)

The Lean theorem proves that inserting the identity at the measured prefix offset emits exactly the same bytes as rendering the full sequence of encoded fields. It covers insertion before the first field, between fields, after the last field and in an empty object. A fresh check confirms the theorem statement, and a missing separator fails the proof. The Rust source check binds the proof's conditions to the staged loop and offset. The theorem uses the existing codec for encoding each field and the producer premise that the nested record bytes encode the exact moved value. Whole-source P6 remains open. [Lean model](inputs/endpoint152/InvocationEncoding.lean) · [Proof and source checks](evidence/endpoint152/invocation-encoding-proof.json)

## Competing writers and failed delivery

The case uses the frozen 256-object program and eight-step history with the retained Stage 145 libraries on isolated tmpfs. Two Store handles prepare different actions at the same exact parent. The winning action matches all eight observations of an independent ordinary run. The losing session receives `SESSION_HISTORY_MOVED` and the journal advances only once.

After acceptance, writing the reply to `/dev/full` yields `ENOSPC`. A separate sink writes all 104,332 reply bytes to `/dev/null` and gets `EINVAL` when its flush performs a sync. Both errors return the original acceptance and leave the session ready to retry delivery. The subsequent reply matches the original bytes. A fresh process delivers the same accepted reply without appending and rejects the losing operation with `SESSION_OPERATION_CONFLICT`.

An independent byte check matches all 14 journal and reply files across the two runs with and without the delivery failures, covering 2,042,013 bytes. This is one controlled interleaving and fresh recovery; it leaves the ext4 lifecycle and device qualification open. [Lifecycle harness](inputs/endpoint152/competing.rs) · [Device-error run](evidence/endpoint152/competing-delivery-probe.json) · [Independent byte comparison](evidence/endpoint152/competing-products.json)

## Readiness

The 50/100 ms endpoint remains unqualified on the frozen workload. Whole-source P1–P8, complete language and lifecycle coverage, deployment qualification and independent release reproduction remain open. The ledger remains at **15 of 52 tasks complete**. [Resident budget](status-151-resident-budget.md) · [Readiness ledger](readiness.md)
