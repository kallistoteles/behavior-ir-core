# Stage 236 — Whole admission and exact operator flags

Strict Charon acquisition starts at the same actual `admit_wire` root in three source trees. The first is Stage 231, the second includes the Stage 235 direct formatter, and the third also classifies exact operators in one pass over their operand types. All retained Core bodies in these configured graphs are structured. The translation runs use the same pinned Aeneas executable and strict settings. [Source patch](./evidence/whole-admission-exact-flags236/typing-only.patch) · [Direct formatter](status-235-direct-decimal-writer.md)

| Tree | Reported primary diagnostics | Reports naming `exact_op_inner` | Exit | Generated files |
| --- | ---: | ---: | ---: | ---: |
| prior | 81 | 1 | 2 | 0 |
| formatter | 81 | 1 | 137 | 0 |
| typing | 80 | 1 | 2 | 0 |

The formatter-only worker exited 137 after reporting 81 diagnostics. Its count covers the output captured before termination. The typing worker terminates with exit 2. At `exact_op_inner`, it passes the former context-join failure in the flag loop and reports the raw pointer metadata read at the two-operand slice pattern. The separate strict run rooted at `exact_op_inner` exits 2 and emits 0 files. The focused run reports that same pointer operation. [Complete run and comparison records](evidence/whole-admission-exact-flags236/audit.json)

The checked Lean classifier states the three original existential tests directly and proves that a single pass computes the same flags for every operand-shape list. Two theorem roots and their selected 552-declaration closure pass fresh default-kernel replay. A substituted proof term is rejected. [Classifier model](evidence/whole-admission-exact-flags236/ExactFlags.lean) · [Expected result](evidence/whole-admission-exact-flags236/ExactFlagsExpected.lean)

Distinct native binaries produce byte-identical type results, conversions and error classes for **198,672** typed inputs. A compiled control excluding plain decimals from exact arithmetic changes 12 outcomes. In the retained two-decimal addition example it returns `Decimal` where the checked candidate returns `Exact(Dimensionless)`. The 202 full admission fixtures, 512 dependency graphs and 91 focused Rust tests also pass. [Native receipts](evidence/whole-admission-exact-flags236/audit.json)

The Lean result covers the flag model. Source correspondence for the complete operator selector and Core, and qualification on the intended physical configuration, remain open. [Reproduction archive](evidence/whole-admission-exact-flags236/archive-index.json) · [Release candidate disposition](status-225-current-candidate-acceptance.md)
