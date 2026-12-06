module
public import DecimalGuards124

@[expose] public section

example : ∀ data : Aeneas.Std.U64,
    rust_decimal.str.overflow_64 data =
      Aeneas.Std.Result.ok (decide (DecimalDecoderBounds122.wideThreshold ≤ data.val)) :=
  DecimalGuards124.narrow_guard

example : ∀ data : Aeneas.Std.U128,
    rust_decimal.str.overflow_128 data =
      Aeneas.Std.Result.ok (decide ((2:Nat)^96 ≤ data.val)) :=
  DecimalGuards124.wide_guard

#print axioms DecimalGuards124.narrow_guard
#print axioms DecimalGuards124.wide_guard
