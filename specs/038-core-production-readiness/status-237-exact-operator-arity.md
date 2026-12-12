# Stage 237 — Exact operator arity

The staged Rust change classifies the operand slice by length and uses checked indexing to retain the original one- and two-operand matches. The exact arithmetic, comparison and fallback branches retain the previous order. The flag scan still sees every supplied operand, including malformed arities. Reversing the projection and reformatting reconstructs the original file byte for byte. The rooted Charon body carries the slice length into the case split and passes index 0 to `One` and indices 0 and 1 in order to `Two`. The fallback reads no operand. [Exact patch](evidence/exact-operator-arity237/arity-only.patch)

Two Lean roots show that checked length and indexing agree with the original match for arbitrary lists. Both roots and their 607-declaration dependency closure pass fresh default-kernel replay. A substituted proof term is rejected. This model assumes the operand slice is represented by its ordered list of elements. [Arity model](evidence/exact-operator-arity237/ExactArity.lean)

Distinct native binaries produce byte-identical result types, conversion sequences and error variants across 198,672 typed outcomes. A compiled control that replaces the second operand with the first changes 61,506 outcomes. It incorrectly accepts decimal-plus-bool as exact arithmetic. The 202 full admission fixtures, 512 dependency graphs and 91 focused Rust tests pass. [Receipts and result bindings](evidence/exact-operator-arity237/audit.json)

| Complete `admit_wire` source | Primary diagnostics | Selector diagnostics | Translation exit | Files |
| --- | ---: | ---: | ---: | ---: |
| parent | 80 | 1 | 2 | 0 |
| candidate | 80 | 1 | 2 | 0 |

In the complete admission translation, the candidate reports the following selector diagnostics.

- `Internal error, please file an issue`

The strict run rooted at the actual `exact_op_inner` body exits 2 and emits 0 files. Its primary diagnostics are recorded below.

- `Internal error, please file an issue`

The diagnostic points to the match that constructs the borrowed operand carrier. The earlier raw pointer diagnostic is absent from both candidate runs. A follow-up should test computing the result inside each arity branch so operand references do not cross that join.

These findings concern the staged admission source. The complete Rust-to-Lean admission relation and deployment qualification remain open. [Evidence index](evidence/exact-operator-arity237/archive-index.json) · [Measured release candidate](status-221-guarded-journal-resident-latency.md)
