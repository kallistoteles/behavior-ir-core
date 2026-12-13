# Stage 526 — Recursive ordinary operators in the ordered registry

The trial moves operand checking and final construction into one Rust helper. It keeps the original operator routing, the original loop body and the original finish function. The earlier Lean translation had 21 copies of the operand-loop body. The new translation emits one shared body while retaining the recursive call to the actual expression dispatcher. [Previous call work](status-525-derived-call-registry.md) · [Source and proof archive](evidence/ordinary-operator-registry526/archive-index.json)

The checked loop visits each operand in source order, including operands after a refusal. It carries the accumulated diagnostics and forwards only successful typed operands. Any child refusal suppresses final construction. When all children succeed, the finishing proof uses the checked type policy and exact constructor and conversion rules. It also checks the actual operand list renderer and type-error text, including the two narrowing messages, under explicit string and type-display contracts.

A recursive tree proof connects the exact operator outcome to the ordered declaration registry. Parameter, field, literal and derived-call entry paths are bound to the corresponding Stage 525 definitions. The proof carries the actual registry, error buffer and earlier-reference invariant through the reached nodes. The conditions for tree coverage, literal decoding, capacity, external operations, conversions and digests are recorded in the archive.

Nine roots pass replay in a fresh Lean kernel. The independent rebindings reject dropping a typed operand and discarding a child's failure. The substituted registry proof is also rejected. [Archive verifier](evidence/ordinary-operator-registry526/verify_packet.py)

The candidate preserves all 1,890 complete public comparisons and passes all 31 tests in six existing native suites. The 56 operator-tree cases include calls inside nested operators, reordered declarations, multiple invalid children and successful comparisons. Public observations match the integrated release. The Lean loop checks the intermediate error-buffer order before public reporting.

The operator theorem covers the ordinary type signatures. Query and reference operators, other expression forms, the remaining literal decoder correspondence and general cycle-search completeness are open. This trial leaves the measured release candidate and the 65 ms p95 acceptance criterion in place. The intended deployment qualification remains open. [Production-readiness assessment](readiness.md)
