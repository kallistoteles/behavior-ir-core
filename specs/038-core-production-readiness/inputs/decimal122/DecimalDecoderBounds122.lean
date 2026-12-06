module
public import DecimalPayload119

@[expose] public section

open Aeneas Aeneas.Std

namespace DecimalDecoderBounds122

open DecimalLegacy115 (Digits Group splitPoint isZero legacyBody legacyGate tailSyntax)
open DecimalMagnitude117 (accumulate AllDigits)
open DecimalPayload119 (digitValue sourceParts)

private theorem body_of_gate (bytes : List U8) (h : legacyGate bytes) :
    legacyBody (DecimalStep114.unsignedBytes bytes) := by
  cases bytes with
  | nil => exact h
  | cons b rest =>
    by_cases hm : b.val = 45
    · simpa [legacyGate, DecimalStep114.unsignedBytes, hm] using h
    · have hn : (b.val == 45) = false := beq_eq_false_iff_ne.mpr hm
      simpa [legacyGate, DecimalStep114.unsignedBytes, hm, hn] using h

private theorem to_digits (xs : List U8) (h : Digits xs) : AllDigits (xs.map digitValue) := by
  intro d hd
  obtain ⟨b, hb, rfl⟩ := List.mem_map.mp hd
  have hb' := h b hb
  unfold DecimalLegacy115.IsDigit at hb'
  unfold digitValue
  omega

private theorem trim_digits (xs : List U8) (h : Digits xs) :
    (xs.map digitValue).dropWhile (fun d => d == 0) = (xs.dropWhile isZero).map digitValue := by
  induction xs with
  | nil => rfl
  | cons b rest ih =>
    have hb := h b (List.mem_cons_self ..)
    have hr : Digits rest := fun b' h' => h b' (List.mem_cons_of_mem _ h')
    unfold DecimalLegacy115.IsDigit at hb
    by_cases hz : b.val = 48
    · have hv : digitValue b = 0 := by simp [digitValue, hz]
      simp [List.dropWhile, isZero, hz, hv, ih hr]
    · have hv : digitValue b ≠ 0 := by unfold digitValue; omega
      have hb0 : (b.val == 48) = false := beq_eq_false_iff_ne.mpr hz
      have hv0 : (digitValue b == 0) = false := beq_eq_false_iff_ne.mpr hv
      simp [List.dropWhile, isZero, hb0, hv0]

/-- The original admitted syntax implies exactly the bounds needed by the decoder. -/
theorem source_bounds (bytes : List U8) (h : legacyGate bytes) :
    (sourceParts bytes).1 < 10^28 ∧ (sourceParts bytes).2.1 ≤ 28 := by
  have hBody := body_of_gate bytes h
  cases hp : splitPoint (DecimalStep114.unsignedBytes bytes) with
  | mk whole tail =>
    simp only [legacyBody, hp] at hBody
    let frac := tail.getD []
    have hf : Digits frac := by
      cases tail with
      | none => simp [frac, Digits]
      | some frac => exact hBody.2.1.2
    have hc : Digits (whole ++ frac) := by
      intro b hb
      rcases List.mem_append.mp hb with hw | hf'
      · exact hBody.1.2 b hw
      · exact hf b hf'
    have limit := (DecimalMagnitude117.magnitude_limit ((whole ++ frac).map digitValue)
      (to_digits _ hc) 28).mpr (by simpa only [trim_digits _ hc, List.length_map] using hBody.2.2.1)
    simpa only [sourceParts, hp] using And.intro limit hBody.2.2.2

private theorem accumulate_append (start : Nat) (left right : List Nat) :
    accumulate start (left ++ right) = accumulate (accumulate start left) right := by
  induction left generalizing start with
  | nil => rfl
  | cons d left ih => exact ih _

private theorem accumulate_ge (start : Nat) (digits : List Nat) :
    start ≤ accumulate start digits := by
  induction digits generalizing start with
  | nil => exact Nat.le_refl _
  | cons d rest ih => exact Nat.le_trans (show start ≤ start * 10 + d by omega) (ih _)

/-- A bound on the final coefficient also bounds every prefix. -/
theorem prefix_bound (left right : List Nat) (limit : Nat)
    (h : accumulate 0 (left ++ right) < limit) :
    accumulate 0 left < limit := by
  rw [accumulate_append] at h
  exact lt_of_le_of_lt (accumulate_ge _ _) h

/-- The library's threshold checks whether it should switch to the wide path. -/
def wideThreshold : Nat := (2^64 - 1) / 10 - 255

theorem narrow_update_safe (m digit : Nat) (hm : m < wideThreshold) (hd : digit < 10) :
    m * 10 + digit < 2^64 := by
  unfold wideThreshold at hm
  omega

theorem short_path_safe (left right : List Nat) (all : AllDigits (left ++ right))
    (h : (left ++ right).length < 18) : accumulate 0 left < 2^64 :=
  prefix_bound left right _ (DecimalMagnitude117.short_legacy_range _ all (by omega))

theorem wide_path_safe (left right : List Nat) (h : accumulate 0 (left ++ right) < 10^28) :
    accumulate 0 left < 2^96 :=
  lt_trans (prefix_bound left right _ h) (by decide)

theorem scale_can_continue (scale remaining : Nat) (h : scale + remaining ≤ 28)
    (hr : 0 < remaining) : scale < 28 := by omega

#print axioms DecimalDecoderBounds122.source_bounds
#print axioms DecimalDecoderBounds122.prefix_bound
#print axioms DecimalDecoderBounds122.narrow_update_safe
#print axioms DecimalDecoderBounds122.wide_path_safe
#print axioms DecimalDecoderBounds122.short_path_safe
#print axioms DecimalDecoderBounds122.scale_can_continue

end DecimalDecoderBounds122
