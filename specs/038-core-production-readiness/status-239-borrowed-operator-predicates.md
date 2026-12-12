# Stage 239 — Borrowed exact operator predicates

The three indexed type tests in the staged exact selector now call private Rust predicates on a shared operand reference. `Wrap` still recognizes only dimensionless exact ratios. `Unwrap`, `Some` and `ValueOr` still recognize every exact unit. Inlining the two predicate bodies and reformatting reconstructs the parent source byte for byte. [Exact patch](evidence/borrowed-operator-predicates239/borrowed-predicates.patch)

Distinct native binaries produce byte-identical result types, conversions and error variants across 198,672 typed outcomes. A compiled control treating nominal exact quantities as dimensionless ratios changes 39 outcomes. The 202 full admission fixtures, 512 dependency graphs and 91 focused Rust tests pass. [Receipts and result bindings](evidence/borrowed-operator-predicates239/audit.json)

| Complete `admit_wire` source | Primary diagnostics | Selector diagnostics | Translation exit | Files |
| --- | ---: | ---: | ---: | ---: |
| parent | 80 | 1 | 2 | 0 |
| candidate | 51 | 0 | 137 | 0 |

The available complete parent run precedes both the scalar fix and the borrowed predicates. The focused selector runs directly compare the scalar-fixed parent and the candidate. The complete candidate terminates with exit 137. Its count covers the captured output before termination. The supervisor recorded no stop reason. Selector reports in the retained candidate output follow.

No primary diagnostic was attributed to this selector in the retained output.

The strict run rooted at the actual `exact_op_inner` body exits 2 and emits 0 files. Its primary diagnostics are recorded below.

- `Internal error` (line 125, `#[derive(Debug, Clone, PartialEq, Eq)]`)

A separate strict run rooted at both actual predicate bodies exits 0 and emits 5 files. Re-emission uses the same input bytes and a Lean-compatible module name. Only the import path changes in the emitted type and function files. The unchanged predicate bodies compile with a transparent Arc payload representation that carries no reference-count or allocation semantics. Four theorem roots and their 2508-declaration dependency closure pass fresh default-kernel replay. A generated control that rejects the dimensionless ratio fails the exact ratio proof. [Predicate proof](evidence/borrowed-operator-predicates239/ExactPredicateProof.lean)

The focused run reaches the pure translator's trait-call simplification at the recursive `Type` equality derive. The follow-up asks directly whether the operands have the `Int` tag at the three comparison sites. Its native results match all 198,672 typed outcomes, 202 module fixtures, 512 graphs and 91 tests. Its compiled control treating Decimal as Int changes 23 outcomes. [Integer-tag patch](evidence/borrowed-operator-predicates239/integer-tag.patch)

The focused integer-tag run exits 0 and emits 6 files, including the complete actual `exact_op_inner` body. The emitted types compile with the recorded value-level library models. Lean rejects the emitted functions with 78 application type mismatches where generated calls pass Unit to one of the three typed closure receivers. The next source experiment can replace these non-capturing closures with named functions. [Compilation receipts](evidence/borrowed-operator-predicates239/audit.json)

These findings concern the staged admission source. The complete Rust-to-Lean admission relation and deployment qualification remain open. [Evidence index](evidence/borrowed-operator-predicates239/archive-index.json) · [Measured release candidate](status-221-guarded-journal-resident-latency.md)
