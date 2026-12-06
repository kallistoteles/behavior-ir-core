module
public import DecimalComposition123

@[expose] public section

example : ∀ (text : Aeneas.Std.Str), DecimalLegacy115.legacyGate text.val →
    ∃ p d, decimal_coefficient.parse_coefficient text = Aeneas.Std.Result.ok (some p) ∧
      DecimalExactModes123.parseModes text.val = some (DecimalCoefficientModel117.partsView p) ∧
      rust_decimal.str.handle_data p.negative true p.magnitude (Aeneas.Std.UScalar.cast .U8 p.scale) =
        Aeneas.Std.Result.ok (Aeneas.Std.core.result.Result.Ok d) ∧
      d.lo.val = p.magnitude.val % 2^32 ∧
      d.mid.val = (p.magnitude.val / 2^32) % 2^32 ∧
      d.hi.val = p.magnitude.val / 2^64 ∧
      d.flags.val = DecimalConstructor121.flagValue p.scale.val
        (DecimalConstructor121.normalizedSign p.magnitude.val p.negative) :=
  DecimalComposition123.accepted_constructor

example : ∀ (bytes : List Aeneas.Std.U8), DecimalLegacy115.legacyGate bytes →
    DecimalExactModes123.parseModes bytes = some (DecimalPayload119.sourceParts bytes) :=
  DecimalExactModes123.admitted_modes_exact

example : ∀ (big point after : Bool) (s : DecimalExactModes123.State) (digits : List Nat),
    DecimalExactModes123.GroupInvariant big point after s digits →
    ∃ t, DecimalExactModes123.runGroup big point after s digits = some t ∧
      t.magnitude = DecimalMagnitude117.accumulate s.magnitude digits ∧
      t.scale = s.scale + (if point then digits.length else 0) ∧
      (t.wide = true → big = true) ∧
      (after = true → t.wide = false → big = true → t.magnitude < DecimalDecoderBounds122.wideThreshold) :=
  DecimalExactModes123.run_group_exact

#print axioms DecimalComposition123.accepted_constructor
#print axioms DecimalExactModes123.admitted_modes_exact
#print axioms DecimalExactModes123.run_group_exact
