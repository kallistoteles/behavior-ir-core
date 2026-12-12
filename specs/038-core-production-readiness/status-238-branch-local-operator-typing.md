# Stage 238 — Branch-local exact operator typing

The staged Rust match branches on the operator and the checked operand length. Each applicable branch reads the original operands and produces the owned typing outcome locally. The previous borrowed enum no longer crosses the joint match. The case-order check reconstructs the parent source byte for byte after reversing the operand projection. It rejects a repeated operand. [Exact patch](evidence/branch-local-operator-typing238/branch-local.patch)

Two independently stated Lean roots check equivalent rule selection and preservation under any common result construction. Both roots and their 788-declaration dependency closure pass fresh default-kernel replay. A substituted proof term is rejected. The model represents the Rust operand slice by an ordered list and characterizes which branch and operand values are passed to the existing rules. [Selection model](evidence/branch-local-operator-typing238/ExactBranch.lean)

Distinct native binaries produce byte-identical result types, conversion sequences and error variants across 198,672 typed outcomes. A compiled control that replaces the second operand with the first changes 13,398 outcomes. It incorrectly accepts decimal-plus-bool as exact arithmetic. The 202 full admission fixtures, 512 dependency graphs and 91 focused Rust tests pass. [Receipts and result bindings](evidence/branch-local-operator-typing238/audit.json)

| Complete `admit_wire` source | Primary diagnostics | Selector diagnostics | Translation exit | Files |
| --- | ---: | ---: | ---: | ---: |
| parent | 80 | 1 | 2 | 0 |
| candidate | 80 | 1 | 2 | 0 |

In the complete admission translation, the candidate reports the following selector diagnostics.

- `Internal error, please file an issue` (line 457, `let scalar = if matches!(kind(a), K::Num) { a } else { b };`)

The strict run rooted at the actual `exact_op_inner` body exits 2 and emits 0 files. Its primary diagnostics are recorded below.

- `Internal error, please file an issue` (line 457, `let scalar = if matches!(kind(a), K::Num) { a } else { b };`)

The first branch-local run reaches the multiplication branch that chooses a borrowed scalar operand. The follow-up computes whether the scalar is an integer directly. In this branch exactly one operand has numeric kind, and every Int has numeric kind. The Lean proof checks that this disjunction matches the original selection, with three roots and a 797-declaration selected closure. Its native comparisons also match all 198,672 typed outcomes, 202 module fixtures, 512 graphs and 91 tests. Its compiled always-integer control changes 22 outcomes. [Scalar patch](evidence/branch-local-operator-typing238/scalar-kind.patch) · [Scalar law](evidence/branch-local-operator-typing238/ExactScalar.lean)

The focused scalar run exits 2 and emits 0 files. Its primary diagnostics are recorded below.

- `Not allowed to expand enumerations with several variants` (line 410, `if matches!(operands[0], Type::Exact(Unit::Dimensionless))`)

A diagnostic replay with the same strict settings and the expansion logger reaches the same refusal. The trace shows the interpreter trying to expand a symbolic `Type` value without branching when it checks the indexed operand in the `Wrap` guard.

These findings concern the staged admission source. The complete Rust-to-Lean admission relation and deployment qualification remain open. [Evidence index](evidence/branch-local-operator-typing238/archive-index.json) · [Measured release candidate](status-221-guarded-journal-resident-latency.md)
