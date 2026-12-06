module
public import DecimalConstructor121

@[expose] public section

example : ∀ (input : Aeneas.Std.Str) (text : String),
    ConstructorText121.bytes input = text.toByteArray →
      ConstructorText121.copy input = Aeneas.Std.Result.ok text :=
  ConstructorText121.copy_exact

example : ∀ (lo mid hi : Aeneas.Std.U32) (negative : Bool) (scale : Aeneas.Std.U32),
    scale.val ≤ 28 →
    ∃ d, rust_decimal.decimal.Decimal.from_parts lo mid hi negative scale = Aeneas.Std.Result.ok d ∧
      d.lo = lo ∧ d.mid = mid ∧ d.hi = hi ∧
      d.flags.val = DecimalConstructor121.flagValue scale.val
        (DecimalConstructor121.normalizedSign (lo.val + mid.val + hi.val) negative) :=
  DecimalConstructor121.from_parts_exact

example : ∀ (negative : Bool) (data : Aeneas.Std.U128) (scale : Aeneas.Std.U8),
    data.val < 2^96 → scale.val ≤ 28 →
    ∃ d, rust_decimal.str.handle_data negative true data scale =
      Aeneas.Std.Result.ok (Aeneas.Std.core.result.Result.Ok d) ∧
      d.lo.val = data.val % 2^32 ∧ d.mid.val = (data.val / 2^32) % 2^32 ∧
      d.hi.val = data.val / 2^64 ∧
      d.flags.val = DecimalConstructor121.flagValue scale.val
        (DecimalConstructor121.normalizedSign data.val negative) :=
  DecimalConstructor121.handle_data_exact

#print axioms ConstructorText121.copy_exact
#print axioms DecimalConstructor121.from_parts_exact
#print axioms DecimalConstructor121.handle_data_exact
