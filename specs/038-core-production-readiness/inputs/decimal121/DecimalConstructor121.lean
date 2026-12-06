module
public import Constructor.Funs

@[expose] public section

open Aeneas Aeneas.Std Result rust_decimal

namespace DecimalConstructor121

/-- Arithmetic view of the decimal flags. -/
def flagValue (scale : Nat) (negative : Bool) : Nat :=
  scale * 2^16 + if negative then 2^31 else 0

def normalizedSign (magnitude : Nat) (negative : Bool) : Bool :=
  if magnitude = 0 then false else negative

private theorem flags_exact (negative : Bool) (scale : U32) (hs : scale.val ≤ 28) :
    ∃ f, decimal.flags negative scale = ok f ∧ f.val = flagValue scale.val negative := by
  let lower : U32 := ⟨scale.bv.shiftLeft 16⟩
  let upper : U32 := ⟨(UScalar.cast_fromBool .U32 negative).bv.shiftLeft 31⟩
  refine ⟨lower ||| upper, ?_, ?_⟩
  · have hLower : (scale <<< 16#u32) = ok lower := rfl
    have hUpper : ((UScalar.cast_fromBool .U32 negative) <<< 31#u32) = ok upper := rfl
    unfold decimal.flags constants.SCALE_SHIFT constants.SIGN_SHIFT
    simp only [hLower, hUpper, Std.bind_ok, lift]
  · have hl : lower.val = scale.val * 2^16 := by
      change (scale.bv <<< (16 : Nat)).toNat = scale.val * 2^16
      rw [BitVec.toNat_shiftLeft, Nat.shiftLeft_eq]
      change (scale.val * 2^16) % (2^32) = scale.val * 2^16
      exact Nat.mod_eq_of_lt (by omega)
    change (lower.bv ||| upper.bv).toNat = flagValue scale.val negative
    rw [BitVec.toNat_or]
    change lower.val ||| upper.val = flagValue scale.val negative
    cases negative with
    | false =>
      change lower.val ||| 0 = flagValue scale.val false
      simp [flagValue, hl]
    | true =>
      change lower.val ||| 2^31 = flagValue scale.val true
      rw [hl, Nat.or_two_pow_eq_add_of_lt (by omega)]
      rfl

theorem from_parts_exact (lo mid hi : U32) (negative : Bool) (scale : U32)
    (hs : scale.val ≤ 28) :
    ∃ d, decimal.Decimal.from_parts lo mid hi negative scale = ok d ∧
      d.lo = lo ∧ d.mid = mid ∧ d.hi = hi ∧
      d.flags.val = flagValue scale.val (normalizedSign (lo.val + mid.val + hi.val) negative) := by
  have zero (x : U32) : x = 0#u32 ↔ x.val = 0 := by
    constructor
    · intro h
      rw [h]
      rfl
    · intro h
      apply UScalar.eq_of_val_eq
      exact h
  have hscale : scale ≤ 28#u32 := hs
  have hmax : decimal.Decimal.MAX_SCALE = ok (28#u32) := by
    unfold decimal.Decimal.MAX_SCALE constants.MAX_SCALE_U32 constants.MAX_SCALE
    rfl
  have hsign :
      (if lo = 0#u32 then
        if mid = 0#u32 then
          if hi = 0#u32 then ok false else ok negative
        else ok negative
      else ok negative) = ok (normalizedSign (lo.val + mid.val + hi.val) negative) := by
    simp only [zero, normalizedSign, Nat.add_eq_zero_iff]
    by_cases h₁ : lo.val = 0 <;> by_cases h₂ : mid.val = 0 <;> by_cases h₃ : hi.val = 0 <;>
      simp [h₁, h₂, h₃]
  obtain ⟨f, hf, fv⟩ := flags_exact (normalizedSign (lo.val + mid.val + hi.val) negative) scale hs
  refine ⟨⟨f,hi,lo,mid⟩, ?_, rfl, rfl, rfl, fv⟩
  unfold decimal.Decimal.from_parts
  simp only [hmax, Std.bind_ok, massert, ite_eq_left hscale, hsign, hf]

private def right (x : U128) (k : Nat) : U128 := ⟨x.bv.ushiftRight k⟩

private theorem right_val (x : U128) (k : Nat) : (right x k).val = x.val / 2^k := by
  change (x.bv >>> k).toNat = x.val / 2^k
  rw [BitVec.toNat_ushiftRight, Nat.shiftRight_eq_div_pow]
  rfl

private theorem right_ok (x : U128) (k : I32) (hn : 0 ≤ k.val) (hk : k.toNat < 128) :
    (x >>> k) = ok (right x k.toNat) := by
  change UScalar.shiftRight_IScalar x k = _
  unfold UScalar.shiftRight_IScalar UScalar.shiftRight
  rw [ite_eq_left hn]
  exact ite_eq_left hk

/-- The selected successful handler reconstructs all 96 bits and its exact flags. -/
theorem handle_data_exact (negative : Bool) (data : U128) (scale : U8)
    (hd : data.val < 2^96) (hs : scale.val ≤ 28) :
    ∃ d, str.handle_data negative true data scale = ok (core.result.Result.Ok d) ∧
      d.lo.val = data.val % 2^32 ∧
      d.mid.val = (data.val / 2^32) % 2^32 ∧
      d.hi.val = data.val / 2^64 ∧
      d.flags.val = flagValue scale.val (normalizedSign data.val negative) := by
  let low : U32 := UScalar.cast .U32 data
  let mid : U32 := UScalar.cast .U32 (right data 32)
  let high : U32 := UScalar.cast .U32 (right data 64)
  let k : U32 := UScalar.cast .U32 scale
  have lowValue : low.val = data.val % 2^32 := UScalar.cast_val_eq .U32 data
  have midValue : mid.val = (data.val / 2^32) % 2^32 := by
    rw [show mid.val = (right data 32).val % 2^32 from UScalar.cast_val_eq .., right_val]
  have highValue : high.val = data.val / 2^64 := by
    rw [show high.val = (right data 64).val % 2^32 from UScalar.cast_val_eq .., right_val]
    exact Nat.mod_eq_of_lt (by omega)
  have scaleValue : k.val = scale.val := by
    change (UScalar.cast .U32 scale).val = scale.val
    rw [UScalar.cast_val_eq]
    change scale.val % 2^32 = scale.val
    exact Nat.mod_eq_of_lt (by omega)
  have topZero : right data 96 = 0#u128 := by
    apply UScalar.eq_of_val_eq
    rw [right_val]
    exact Nat.div_eq_of_lt hd
  have zero : low.val + mid.val + high.val = 0 ↔ data.val = 0 := by
    rw [lowValue, midValue, highValue]
    constructor
    · intro h
      have h₁ := Nat.mod_add_div data.val (2^32)
      have h₂ := Nat.mod_add_div (data.val / 2^32) (2^32)
      have h₃ : (data.val / 2^32) / 2^32 = data.val / 2^64 := by
        rw [Nat.div_div_eq_div_mul]
        rfl
      omega
    · intro h
      simp [h]
  obtain ⟨d, hv, hl, hm, hh, hf⟩ :=
    from_parts_exact low mid high negative k (scaleValue.symm ▸ hs)
  refine ⟨d, ?_, (congrArg UScalar.val hl).trans lowValue,
      (congrArg UScalar.val hm).trans midValue, (congrArg UScalar.val hh).trans highValue, ?_⟩
  · have h96 : (data >>> 96#i32) = ok (right data 96) := right_ok data _ (by decide) (by decide)
    have h32 : (data >>> 32#i32) = ok (right data 32) := right_ok data _ (by decide) (by decide)
    have h64 : (data >>> 64#i32) = ok (right data 64) := right_ok data _ (by decide) (by decide)
    unfold str.handle_data
    simp only [h96, h32, h64, topZero, Std.bind_ok, massert, ite_true, lift]
    change Std.bind (decimal.Decimal.from_parts low mid high negative k)
      (fun x => ok (core.result.Result.Ok x)) = ok (core.result.Result.Ok d)
    rw [hv, Std.bind_ok]
  · simpa only [scaleValue, normalizedSign, zero] using hf

#print axioms DecimalConstructor121.from_parts_exact
#print axioms DecimalConstructor121.handle_data_exact

end DecimalConstructor121
