# Stage 231 — Numeric text in current admission

The private tree `cd42343d5bb9221284a059af3afec28c0d9e6e8c` applies the ASCII-zero and UTF-8 character operations from Stages 090 and 099, and the five concrete iterator adapters from Stage 098, to the current whole admission root. The decimal parser still removes at most one leading minus and splits at the first dot. Leading and trailing zero scans use ASCII bytes. The iterator adapters keep the same collection order and clone the same element. [Patch from Stage 230](evidence/admission-numeric-formats231/numeric-only.patch) · [Cumulative patch](evidence/admission-numeric-formats231/variant.patch)

| Check | Result |
| --- | --- |
| Complete text and wire admissions | 202 fixtures match the original output, with 97 accepted and 105 refused |
| Exhaustive three-vertex dependency graphs | All 512 complete original results agree and the independent order/cycle oracle passes |
| Unchanged focused Rust suites | 91 passes across 15 suites |
| Public decimal parsing | 271,453 short input strings and 90 longer boundary strings match exactly |
| Public exact rounding | 69,660 results match, including all six modes plus normalized output and errors |
| Compiled numeric mutation | Checking for leading ones changes 919 public results |
| Strict whole `admit_wire` extraction | 697 Structured local bodies across 18 source files |
| Strict whole Lean translation | 1255 prepasses, exit 2, 0 generated files. The earlier trailing-trim declaration is absent. The variant retains 0 distinct inspected Pattern names. |
| Strict `fraction_end` leaf translation | Exit 0 and 5 generated files from the exact tested Rust source |

The translator reports 81 primary diagnostics and 162 accompanying records. The five most frequently named owners are `behavior_core::admit::typecheck` (25), `behavior_core::admit::resolve` (13), `behavior_core::wire::admission_json` (13), `behavior_core::admit::hash` (12), `behavior_core::semantic::types` (8). These counts summarize the reported operations and do not establish independent root causes.

Its first reported signature is `behavior_core::semantic::types::exact_op_inner`.

The leaf output includes a template external declaration for the string byte view. That template carries an axiom and remains outside the accepted proof artifacts. The initial local leaf driver reused an output filename, so its successful extraction was replayed under a new translation filename using the exact same IR. Two bounded Lean attempts, at 60 and 120 seconds, both expired while importing the generated Types module. The proposed loop claims have no checked theorem in this packet.

The guarded Journal release candidate remains the production-readiness subject. The combined admission experiment establishes finite equivalence evidence for the tested operations and a translation diagnostic. Complete source correspondence and supported physical deployment qualification are open. [Audit](evidence/admission-numeric-formats231/audit.json) · [Reproduction archive](evidence/admission-numeric-formats231/archive-index.json) · [Candidate disposition](status-225-current-candidate-acceptance.md)
