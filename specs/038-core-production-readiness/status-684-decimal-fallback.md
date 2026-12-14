# Decimal fallback bounds at a common scale

The actual `value_or` branch reuses the largest numerator and denominator bounds of its two input facts. When both alternatives have known scales and coefficient bounds, it raises each coefficient bound by the difference between its original scale and the shared maximum scale. It then takes the larger adjusted bound. The derivation preserves the selected rational value exactly, including when the optional input is absent. The theorem relating finite values to a bound requires that both input bounds hold and that the emitted coefficient bound is below saturation.

The correspondence uses the actual `join`, the ordered child lookups and the checked parent finalization on tree `158c995bd9e3cc06a19cb88d99e3bd9e57f3bd1a`. The external option pairing contract remains explicit. The mathematical pairing calculation, maximum and saturation correspondence are checked in Lean. Primitive and runtime premises remain obligations for production qualification.

Seven roots replay in a fresh Lean kernel. The substituted proof fails, and the unchanged correspondence proof rejects a coefficient bound that takes the largest original digit count without scale adjustment. Two locked native builds produce byte-identical public verifier observations for nine independent cases covering unequal scales in either order, signed alternatives, normalized scales, zero, absent input and a scale gap of 28.

The measured runtime tree remains `f991097c41674442399c5141b2b660d536ddb47b`. The readiness ledger records 15 complete and 37 open. [Production readiness assessment](readiness.md)

[Evidence manifest](evidence/decimal-fallback684/archive-index.json) · [Packet verifier](evidence/decimal-fallback684/verify_packet.py)
