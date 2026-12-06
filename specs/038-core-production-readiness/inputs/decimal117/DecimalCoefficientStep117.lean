module
public import DecimalCoefficient.Funs
@[expose] public section
open Aeneas Aeneas.Std Result
open decimal_coefficient

namespace DecimalCoefficientStep117

private theorem total {α : Type} (m : Result α) (post : α → Prop) (h : WP.spec m post) :
    ∃ r, m = ok r ∧ post r := by
  cases m using Result.cases with
  | ret x => exact ⟨x, rfl, (WP.spec_ok x).mp h⟩
  | vis e k => exact False.elim ((WP.spec_vis e k).mp h)
  | div => exact False.elim (WP.spec_div.mp h)

theorem digit_exact (s : Scan) (b : U8)
    (hm : s.magnitude.val < 10^28) (hf : s.scale.val ≤ 28)
    (hd : 48 ≤ b.val ∧ b.val ≤ 57) :
    ∃ (m : U128) (f : U32),
      m.val = s.magnitude.val * 10 + (b.val - 48) ∧
      f.val = s.scale.val + (if s.after_point then 1 else 0) ∧
      Scan.advance s b =
        ok (if m.val < 10^28 ∧ f.val ≤ 28 then
          some { s with magnitude := m, scale := f, last_was_digit := true } else none) := by
  have max128 : 10^29 ≤ U128.max := by rw [U128.max_eq]; decide
  have max32 : 29 ≤ U32.max := by rw [U32.max_eq]; decide
  have hmul : s.magnitude.val * (10#u128 : U128).val ≤ U128.max := by
    change s.magnitude.val * 10 ≤ U128.max
    omega
  obtain ⟨product, hproduct, hprod⟩ := total _ _ (U128.mul_spec hmul)
  change product.val = s.magnitude.val * 10 at hprod
  have hsub : (48#u8 : U8).val ≤ b.val := hd.1
  obtain ⟨digit, hdigit, hdval, _⟩ := total _ _ (U8.sub_spec hsub)
  change digit.val = b.val - 48 at hdval
  let wide := UScalar.cast .U128 digit
  have hwide : wide.val = digit.val :=
    UScalar.cast_val_mod_pow_greater_numBits_eq .U128 digit (by decide)
  have hAdd : product.val + wide.val ≤ U128.max := by rw [hprod, hwide, hdval]; omega
  obtain ⟨m, hmadd, hmval⟩ := total _ _ (U128.add_spec hAdd)
  have hmval' : m.val = s.magnitude.val * 10 + (b.val - 48) := by
    rw [hmval, hprod, hwide, hdval]
  let inc : U32 := if s.after_point then 1#u32 else 0#u32
  have hv : inc.val = (if s.after_point then 1 else 0) := by
    dsimp [inc]
    split <;> simp
  have hinc : (if s.after_point then ok 1#u32 else ok 0#u32) = ok inc := by
    by_cases h : s.after_point = true <;> simp [h, inc]
  obtain ⟨f, hfadd, hfval⟩ := total _ _ (U32.add_spec (x := s.scale) (y := inc)
    (by rw [hv]; split <;> omega))
  have hlo : 48#u8 ≤ b := by scalar_tac
  have hhi : b ≤ 57#u8 := by scalar_tac
  have hc : m ≥ MAGNITUDE_LIMIT ↔ 10^28 ≤ m.val := by
    unfold MAGNITUDE_LIMIT
    scalar_tac
  have hd' : f > FRACTION_LIMIT ↔ 28 < f.val := by
    unfold FRACTION_LIMIT
    scalar_tac
  refine ⟨m, f, hmval', hfval.trans (congrArg (s.scale.val + ·) hv), ?_⟩
  simp only [Scan.advance, ite_eq_left hlo, ite_eq_left hhi, hproduct, hdigit,
    lift, Std.bind_ok, ← show wide = UScalar.cast .U128 digit from rfl, hmadd, hinc, hfadd, hc, hd']
  by_cases hm : m.val < 10^28
  · rw [ite_eq_right (Nat.not_le_of_lt hm)]
    by_cases hf : f.val ≤ 28
    · have h : m.val < 10^28 ∧ f.val ≤ 28 := ⟨hm,hf⟩
      rw [ite_eq_right (Nat.not_lt_of_ge hf), ite_eq_left h]
    · have h : ¬ (m.val < 10^28 ∧ f.val ≤ 28) := fun h => hf h.2
      rw [ite_eq_left (Nat.lt_of_not_ge hf), ite_eq_right h]
  · have h : ¬ (m.val < 10^28 ∧ f.val ≤ 28) := fun h => hm h.1
    rw [ite_eq_left (Nat.le_of_not_gt hm), ite_eq_right h]

#print axioms DecimalCoefficientStep117.digit_exact
end DecimalCoefficientStep117
