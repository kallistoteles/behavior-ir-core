# Lazy field selection and ordered Sum

This trial extracts the Rust `value_or` control flow through the borrowed evaluator interface. When the optional operand returns a present value or reports an error, the default is unevaluated. When it returns absence, the default receives the reader state reached by the first operand. All previous field selections and Sum arithmetic definitions retain the same generated definitions on the combined tree.

Seven correspondence roots replay in a fresh Lean kernel. They establish the exact fallback outcome, the reached reader state on success or error, and the composed ordered Sum over field operands. The composition uses explicit contracts for operand addressing, typed decoding, provider error formatting and the underlying library operations. The extraction of the concrete scalar decoder succeeded separately on the same Rust source. Its correspondence and integration with the full evaluator are open.

The fixed proof rejects a model that skips the default on absence. The trial reproduces 25 earlier fold observations and ten candidate-field records byte for byte, including the baseline legacy replay refusal for uncaptured provider error text. Eight locked integration suites pass with 76 tests.

The detached Rust tree `10f37e12d8138a59176ce9c96cd47c72f520ca3f` remains a research trial. The selected measured tree is `f991097c41674442399c5141b2b660d536ddb47b`, which passed five frozen resident LegacySync cells with a maximum of 64.91 ms p95. The production ledger remains at 15 of 52 requirements complete.

[Production readiness assessment](readiness.md) · [Evidence manifest](evidence/lazy-field-sum691/archive-index.json) · [Packet verifier](evidence/lazy-field-sum691/verify_packet.py)
