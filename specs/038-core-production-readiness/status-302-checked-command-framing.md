# Stages 298–303 — Checked command framing

The staged encoder keeps each checked write and its error inside the call, appends reference bytes in order, and preserves the first field error. Strict extraction rooted in command declaration, emission, intent, action identity and module identity emits six artifacts on the exact staged tree 601e22b29950143c558f927922fadb3620e6fc1a. The preceding attempt stops in the declaration loop and at an early return in the intent loop. [Exact patch](evidence/checked-command-framing302/checked-encoder.patch) · [Audit](evidence/checked-command-framing302/audit.json) · [Raw receipts](evidence/checked-command-framing302/archive-index.json)

Two distinct native builds match 32 full evaluations and one effectless-action refusal. Each build passes 59 unchanged command, legacy and frozen hash tests, including the independent five-domain byte oracle. The cases include empty lists, distinct and repeated digests, reordered inputs and UTF-8 payloads.

The full native Core suite on the same staged tree records 568 passes and 2 existing ignores. [Full Core suite](evidence/checked-command-framing302/core-suite303.json) · [Test log](evidence/checked-command-framing302/core-suite303.log.xz)

The exported Lean still encounters a SHA-256 dependency type mismatch. Ten matching framing declarations are checked separately without changing their emitted bodies. Fresh kernel replay checks five roots and 4626 declarations using a modeled string conversion and explicit scalar and slice models. The roots cover ordered digest concatenation, prefix bytes, both append operations and preserving the buffer on a count rejection. A missing reference-byte append violates the proof, and a substituted invalid proof term is rejected by the fresh kernel.

Whole admission on the identical tree removes seven semantic-hashing diagnostics. The other 35 named diagnostics match Stage 297, and the translator emits zero Lean files in this broader scope. The whole semantic hashing and admission correspondence remain open. [Whole admission baseline](status-297-whole-admission-after-graph.md) · [Production-readiness ledger](readiness.md)
