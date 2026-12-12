# Stage 241 — Explicit public operator typing

The staged Rust path checks the original operand count before indexing. A fixed-scale operand retains the exact selector's original conversions. Other successful exact comparisons and arithmetic operations explicitly lift the integer operands. Boolean lists and fixed-scale scans still stop on the first decisive operand. The exact selector from Stage 240 is called before the general rules. [Source patch](evidence/explicit-operator-typing241/checked-operands.patch)

Distinct native binaries produce byte-identical result types, conversions and error variants across 215,280 typed outcomes, including operator inputs with 4, 8, 32 and 128 operands. A compiled control suppressing the integer-to-decimal conversion changes 79 outcomes. The 202 full admission fixtures, 512 dependency graphs and 91 focused Rust tests pass. [Receipts and result bindings](evidence/explicit-operator-typing241/audit.json)

| Complete `admit_wire` source | Captured primary diagnostics | Public typing and exact wrapper diagnostics | Translation exit | Files |
| --- | ---: | ---: | ---: | ---: |
| parent | 79 | 2 | 2 | 0 |
| candidate | 44 | 0 | 137 | 0 |

The rooted whole runs use the same strict settings and compiler. A run that exits 137 supplies only the diagnostics captured before termination. The supervisor stop field is retained with the raw receipts. [Evidence index](evidence/explicit-operator-typing241/archive-index.json)

The strict run rooted at actual public `type_of_op` exits 2 and emits 0 files.

- `Internal error, please file an issue` (line 351, `for operand in operands {`)
- `Internal error, please file an issue` (line 659, `for operand in operands {`)

A separate strict run rooted at `exact_op` and `check_arity` exits 2 and emits 0 files.

- `Internal error, please file an issue` (line 351, `for operand in operands {`)

The first focused runs reach the explicit loops with early exit. A follow-up uses an index checked against the operand length, with the original short-circuit conditions. A Lean list model proves equivalence to both existential and universal scans at every valid or out-of-range start index. Three roots and their 1511-declaration dependency closure pass fresh default-kernel replay. A substituted proof term is rejected. [Indexed source patch](evidence/explicit-operator-typing241/indexed-scans.patch) · [Scan model](evidence/explicit-operator-typing241/IndexedScan.lean)

The follow-up agrees on all 215,280 native typing outcomes, all 202 module fixtures, 512 graphs and 91 focused tests. A compiled control that accepts a non-Boolean member in a Boolean list changes 5,684 outcomes.

The follow-up public operator run exits 134 with 0 files. The translator runtime reports an allocation failure during minor garbage collection under the recorded 4 GiB address-space cap.

- `Unexpected` (line 361, `lifted.push(if is_plain_int(operand) {`)

The follow-up exact wrapper and arity run exits 2 with 0 files.

- `Unexpected` (line 361, `lifted.push(if is_plain_int(operand) {`)

The captured Charon body reserves the ordinary mutable receiver of `Vec::push` before it calls the integer predicate and branches on the conversion value. The push consumes the reserved receiver and the selected conversion. This gives a concrete test for evaluating the conversion before borrowing the vector. The diagnostic alone does not establish that the reservation is the only cause.

The prior generated selector laws apply to the Stage 240 subject under its recorded library models. The complete reference-typing relation, public admission relation, native library adequacy and physical deployment qualification remain open. [Checked exact selector](status-240-checked-exact-operator-selector.md)
