import Format235.Funs

open Aeneas Aeneas.Std Result ControlFlow Error

namespace Admission235

/-- Least-significant zeroes already omitted from the fractional part. -/
def TrimState (digits : Slice U8) (scale least : Usize) : Prop :=
  least.val ≤ scale.val ∧ least.val ≤ digits.val.length ∧
  ∀ offset, offset < least.val → digits.val[offset]? = some 0#u8

def TrimResult (digits : Slice U8) (scale least : Usize) : Prop :=
  TrimState digits scale least ∧
    (least.val < scale.val → least.val < digits.val.length →
      digits.val[least.val]? ≠ some 0#u8)

private theorem trim_body (digits : Slice U8) (scale least : Usize)
    (state : TrimState digits scale least) :
    behavior_core.exact.write_decimal_digits_loop0.body digits scale least ⦃ r =>
      match r with
      | .done offset => TrimResult digits scale offset
      | .cont next => TrimState digits scale next ∧
          scale.val - next.val < scale.val - least.val ⦄ := by
  unfold behavior_core.exact.write_decimal_digits_loop0.body
  by_cases fraction : least < scale
  · simp only [ite_eq_left fraction]
    have fractionNat : least.val < scale.val := by scalar_tac
    by_cases inSlice : least < Slice.len digits
    · simp only [ite_eq_left inSlice]
      have inside : least.val < digits.val.length := by scalar_tac
      apply WP.spec_bind (Slice.index_usize_spec digits least inside)
      intro digit actual
      have readDigit : digits.val[least.val]? = some digit := by
        rw [List.getElem?_eq_getElem inside, ← actual]
      by_cases zero : digit = 0#u8
      · simp only [ite_eq_left zero]
        have incrementBound : least.val + (1#usize).val ≤ Usize.max := by scalar_tac
        apply WP.spec_bind (Usize.add_spec incrementBound)
        intro next computed
        have nextValue : next.val = least.val + 1 := by simpa using computed
        apply (WP.spec_ok (cont next)).mpr
        refine ⟨⟨by omega, by omega, ?_⟩, by omega⟩
        intro offset below
        by_cases last : offset = least.val
        · rw [last, readDigit, zero]
        · exact state.2.2 offset (by omega)
      · simp only [ite_eq_right zero, WP.spec_ok]
        refine ⟨state, ?_⟩
        intro _ _
        rw [readDigit]
        simpa using zero
    · simp only [ite_eq_right inSlice, WP.spec_ok]
      have outside : digits.val.length ≤ least.val := by scalar_tac
      exact ⟨state, fun _ impossible => by omega⟩
  · simp only [ite_eq_right fraction, WP.spec_ok]
    have outside : scale.val ≤ least.val := by scalar_tac
    exact ⟨state, fun impossible _ => by omega⟩

theorem generated_trim (digits : Slice U8) (scale : Usize) :
    behavior_core.exact.write_decimal_digits_loop0 digits scale 0#usize ⦃ least =>
      TrimResult digits scale least ⦄ := by
  unfold behavior_core.exact.write_decimal_digits_loop0
  apply loop.spec_decr_nat (fun (least : Usize) => scale.val - least.val) (TrimState digits scale)
  · intro least state
    apply WP.spec_mono (trim_body digits scale least state)
    intro result condition
    cases result <;> simpa using condition
  · refine ⟨by scalar_tac, by scalar_tac, ?_⟩
    intro offset impossible
    have zero : (0#usize).val = 0 := by simp
    omega

def digitsValue (digits : List U8) : Nat :=
  digits.foldr (fun digit value => digit.val + 10 * value) 0

theorem zero_prefix_value (digits : List U8) (cut : Nat)
    (inside : cut ≤ digits.length)
    (zero : ∀ i, i < cut → digits[i]? = some 0#u8) :
    digitsValue digits = 10^cut * digitsValue (digits.drop cut) := by
  induction cut generalizing digits with
  | zero => simp
  | succ cut ih =>
    cases digits with
    | nil => simp at inside
    | cons first tail =>
      have firstZero : first = 0#u8 := by simpa using zero 0 (by omega)
      have tailZero (i : Nat) (below : i < cut) : tail[i]? = some 0#u8 := by
        simpa using zero (i + 1) (by omega)
      have short : cut ≤ tail.length := by simpa using inside
      subst first
      have digit : (0#u8).val = 0 := by simp
      change (0#u8).val + 10 * digitsValue tail = 10^(cut + 1) * digitsValue (tail.drop cut)
      rw [digit, Nat.zero_add, ih tail short tailZero, Nat.pow_succ]
      ac_rfl

/-- The native trim leaves the represented decimal value unchanged under the returned scale. -/
theorem generated_preserves_value (digits : Slice U8) (scale : Usize) :
    behavior_core.exact.write_decimal_digits_loop0 digits scale 0#usize ⦃ cut =>
      digitsValue digits.val * 10^(scale.val - cut.val) =
        digitsValue (digits.val.drop cut.val) * 10^scale.val ⦄ := by
  apply WP.spec_mono (generated_trim digits scale)
  intro cut result
  have state := result.1
  have inside := state.1
  have power : (10 : Nat)^scale.val = 10^cut.val * 10^(scale.val - cut.val) := by
    rw [← Nat.pow_add]
    congr 1
    omega
  rw [zero_prefix_value digits.val cut.val state.2.1 state.2.2, power]
  ac_rfl

#print axioms generated_trim
#print axioms generated_preserves_value
end Admission235
