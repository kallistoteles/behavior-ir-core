# Core038 status 114 — checked decimal validator from extracted Rust

The indexed decimal recognizer now translates under the existing strict Aeneas
105 configuration. Its generated Lean code agrees with a separate model over
natural numbers for every input in the Lean slice representation. Production
Core still uses its existing parser.

The Rust experiment keeps the byte slice fixed. Each loop iteration reads one
byte and calls a pure function that returns the next state or rejects the input.
Putting the two counters and grammar flags into one value gave the translator a
loop it could handle. A smaller indexed loop also translated. This experiment
used the existing translator and its two-iteration fixed-point check without
adding opacity, exclusions, or changes to the extracted IR.
[Exact Rust input](inputs/decimal114/decimal_text_gate.rs).

| Check | Result |
| --- | --- |
| Native comparison to the copied original lexical gate | 1,957,464 matching comparisons and 13 independent expectations |
| Promoted MIR extraction and strict Aeneas translation | Both exited 0. The output includes the concrete byte view, state step, loop and text entry point |
| Lean elaboration and separate expected types | Four declarations check. Their only axioms are `propext`, `Classical.choice`, and `Quot.sound` |
| Fresh default Lean kernel | The selected export contains 4,745 declarations and is accepted |
| Wrong 28-digit boundary in actual Rust | The native comparison fails. The modified Rust still extracts and translates. The unchanged Lean proof fails on the changed condition |
| Invalid proof term in the selected export | A fresh kernel rejects the modified export with a declaration type mismatch |

An independent review identified a missing link between the source hashes and
the compiled inputs read by the exporter. A fresh build from the four exact
source files recorded all 20 compiler outputs and checked them again after
export. It reproduced the kernel-checked export byte for byte.

The step theorem assumes both counters are within 28. The loop theorem derives
the next counters' bounds, justifies every index and increment, and proves
termination by induction on the remaining bytes. The byte and text entry point
theorems establish those starting conditions and return exactly the model's
Boolean result. This checks an isolated recognizer. The universal connection
between the model and the original string-splitting lexical gate remains open.
The native compiler/representation connection, numeric decoding with
`Decimal::from_str_exact`, full admission, and product acceptance also remain
open.

The first standalone Lean launch failed to create a thread under its launch
configuration. The retry used the existing SDK invocation and completed. A
first replay launcher compared two tool reference records with different
metadata fields and stopped before the export. The retry compared the pinned
path and SHA256 and completed the export and both kernel checks.

No production latency claim follows. There are 15 checked tasks and 37 open.

[Proof source](inputs/decimal114/DecimalStep114.lean) ·
[Separate audit](inputs/decimal114/Audit114.lean) ·
[Generated functions](inputs/decimal114/DecimalTextGate/Funs.lean) ·
[Commands and results](evidence/decimal-proof114.json)
