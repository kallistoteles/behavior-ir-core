module
public import DecimalDecoderBounds122

@[expose] public section

example : ∀ (bytes : List Aeneas.Std.U8), DecimalLegacy115.legacyGate bytes →
    (DecimalPayload119.sourceParts bytes).1 < 10^28 ∧
    (DecimalPayload119.sourceParts bytes).2.1 ≤ 28 :=
  DecimalDecoderBounds122.source_bounds

example : ∀ (m digit : Nat), m < DecimalDecoderBounds122.wideThreshold → digit < 10 →
    m * 10 + digit < 2^64 :=
  DecimalDecoderBounds122.narrow_update_safe

example : ∀ (left right : List Nat), DecimalMagnitude117.AllDigits (left ++ right) →
    (left ++ right).length < 18 → DecimalMagnitude117.accumulate 0 left < 2^64 :=
  DecimalDecoderBounds122.short_path_safe

example : ∀ (left right : List Nat), DecimalMagnitude117.accumulate 0 (left ++ right) < 10^28 →
    DecimalMagnitude117.accumulate 0 left < 2^96 :=
  DecimalDecoderBounds122.wide_path_safe

example : ∀ (scale remaining : Nat), scale + remaining ≤ 28 → 0 < remaining → scale < 28 :=
  DecimalDecoderBounds122.scale_can_continue

#print axioms DecimalDecoderBounds122.source_bounds
#print axioms DecimalDecoderBounds122.narrow_update_safe
#print axioms DecimalDecoderBounds122.short_path_safe
#print axioms DecimalDecoderBounds122.wide_path_safe
#print axioms DecimalDecoderBounds122.scale_can_continue
