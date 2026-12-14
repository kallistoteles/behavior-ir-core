# Exact runtime addition and Decimal conversion

The strict extraction binds `Exact::checked`, `Exact::bits`, `Exact::add` and `Exact::to_dec` on trial tree `158c995bd9e3cc06a19cb88d99e3bd9e57f3bd1a`. The two bit tests accept exactly when both the reduced numerator's magnitude and the denominator are below (2^{511}), under the named rational-library contracts. Addition invokes this check on the reduced mathematical sum.

For a zero starting value and supplied native terms, the Stage 685 bounds for every mathematical prefix suffice for a sequence of the actual checked additions. The sequence model also identifies the first oversized addition, including when later values could cancel the excess. This theorem uses the actual Rust addition at each step. The proof of the evaluator's loop, row-to-value correspondence and first evaluation error remains open.

Decimal conversion tests whether it can produce a finite candidate, accepts only a candidate that parses, and checks scale, coefficient magnitude and equality after the round trip. The correspondence starts from the named contracts for finite decimal expansion, parsing, scalar parts and comparison. A result can meet the exact arithmetic bound and still exceed the Decimal type's size or scale.

The older feature 004 contract describes a 512-bit runtime allowance. The implementation and admission guard on this tree both use 511. A native numerator at (2^{511}-1) is accepted, while the next increment is refused at that operation. The working runtime and historical contract are preserved, and this finding should inform reconciliation of the governing documentation.

Eleven roots replay in a fresh Lean kernel. The substituted proof and the wider 512-bit mathematical bound fail the controls. Both locked native builds produce byte-identical observations in 19 cases. Independently calculated results include positive and negative numerator limits, denominator growth and reduction, exact cancellation, a 28-place decimal, an unrepresentable scale and overflow at final Decimal conversion.

The measured runtime tree remains `f991097c41674442399c5141b2b660d536ddb47b`, and the production ledger records 15 complete and 37 open. [Production readiness assessment](readiness.md)

[Evidence manifest](evidence/exact-runtime686/archive-index.json) · [Packet verifier](evidence/exact-runtime686/verify_packet.py)
