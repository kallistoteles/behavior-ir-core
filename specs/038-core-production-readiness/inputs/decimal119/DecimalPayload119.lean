module
public import DecimalGateBridge118
public import DecimalMagnitude117

@[expose] public section

open Aeneas Aeneas.Std Result

namespace DecimalPayload119

open DecimalLegacy115 (splitPoint legacyGate)
open DecimalMagnitude117 (accumulate)
open DecimalCoefficientModel117 (partsView)

abbrev State := DecimalCoefficientModel117.State

def digitValue (b : U8) : Nat := b.val - 48

/-- Digits still to be consumed and their contribution to the scale. -/
private def remainder (afterPoint : Bool) (xs : List U8) : List U8 × Nat :=
  if afterPoint then (xs, xs.length)
  else
    let (whole, tail) := splitPoint xs
    (whole ++ tail.getD [], (tail.getD []).length)

private def finish (negative : Bool) (s : State) (xs : List U8) : Nat × Nat × Bool :=
  let (digits, scale) := remainder s.afterPoint xs
  (accumulate s.magnitude (digits.map digitValue), s.scale + scale, negative)

private theorem remainder_digit (afterPoint : Bool) (b : U8) (xs : List U8)
    (h : b.val ≠ 46) :
    remainder afterPoint (b :: xs) =
      (b :: (remainder afterPoint xs).1,
        (remainder afterPoint xs).2 + (if afterPoint then 1 else 0)) := by
  cases afterPoint with
  | false =>
    cases hs : splitPoint xs with
    | mk whole frac => simp [remainder, splitPoint, h, hs]
  | true => simp [remainder]

private theorem finish_digit (negative : Bool) (s : State) (b : U8) (xs : List U8)
    (hb : b.val ≠ 46) :
    finish negative { s with
      magnitude := s.magnitude * 10 + digitValue b
      scale := s.scale + (if s.afterPoint then 1 else 0)
      lastDigit := true } xs = finish negative s (b :: xs) := by
  simp only [finish, remainder_digit _ _ _ hb, List.map_cons, accumulate]
  have hscale : (s.scale + (if s.afterPoint then 1 else 0)) + (remainder s.afterPoint xs).2 =
      s.scale + ((remainder s.afterPoint xs).2 + (if s.afterPoint then 1 else 0)) := by ac_rfl
  rw [hscale]

private theorem finish_point (negative : Bool) (s : State) (b : U8) (xs : List U8)
    (hp : b.val = 46) (hs : s.afterPoint = false) :
    finish negative { s with afterPoint := true, lastDigit := false } xs =
      finish negative s (b :: xs) := by
  simp [finish, remainder, splitPoint, hp, hs]

private theorem advance_finish (negative : Bool) (s t : State) (b : U8) (xs : List U8)
    (h : DecimalCoefficientModel117.modelAdvance s b.val = some t) :
    finish negative t xs = finish negative s (b :: xs) := by
  by_cases hd : 48 ≤ b.val ∧ b.val ≤ 57
  · have hb : b.val ≠ 46 := by omega
    by_cases hlimit : s.magnitude * 10 + (b.val - 48) < 10 ^ 28 ∧
        s.scale + (if s.afterPoint then 1 else 0) ≤ 28
    · simp only [DecimalCoefficientModel117.modelAdvance, ite_eq_left hd, ite_eq_left hlimit] at h
      cases h
      exact finish_digit negative s b xs hb
    · simp only [DecimalCoefficientModel117.modelAdvance, ite_eq_left hd, ite_eq_right hlimit,
        reduceCtorEq] at h
  · simp only [DecimalCoefficientModel117.modelAdvance, ite_eq_right hd] at h
    split at h
    · rename_i hp
      cases h
      exact finish_point negative s b xs hp.1 hp.2.2
    · contradiction

private theorem scan_finish (negative : Bool) (s : State) (xs : List U8) (out : Nat × Nat × Bool)
    (h : DecimalCoefficientModel117.modelScan negative s xs = some out) :
    out = finish negative s xs := by
  induction xs generalizing s with
  | nil =>
    simp only [DecimalCoefficientModel117.modelScan] at h
    split at h
    · cases h
      cases s.afterPoint <;> simp [finish, remainder, splitPoint, accumulate, *]
    · contradiction
  | cons b xs ih =>
    simp only [DecimalCoefficientModel117.modelScan] at h
    cases hs : DecimalCoefficientModel117.modelAdvance s b.val with
    | none => simp [hs] at h
    | some t =>
      simp only [hs] at h
      exact (ih t h).trans (advance_finish negative s t b xs hs)

/-- Independent closed form of the decimal components for input passing the original checks. -/
def sourceParts (bytes : List U8) : Nat × Nat × Bool :=
  let (whole, tail) := splitPoint (DecimalStep114.unsignedBytes bytes)
  let fraction := tail.getD []
  (accumulate 0 ((whole ++ fraction).map digitValue),
    fraction.length, bytes.head?.any (fun b => b.val == 45))

private theorem parse_finish (xs : List U8) (out : Nat × Nat × Bool)
    (h : DecimalCoefficientModel117.parseModel xs = some out) :
    out = sourceParts xs := by
  cases xs with
  | nil => simp [DecimalCoefficientModel117.parseModel] at h
  | cons b xs =>
    by_cases hn : b.val = 45
    · simp only [DecimalCoefficientModel117.parseModel, ite_eq_left hn] at h
      have hv := scan_finish true _ xs out h
      cases hs : splitPoint xs
      simpa [finish, remainder, sourceParts, DecimalStep114.unsignedBytes, hn, hs] using hv
    · simp only [DecimalCoefficientModel117.parseModel, ite_eq_right hn] at h
      have hv := scan_finish false _ (b :: xs) out h
      have hsign : (b.val == 45) = false := beq_eq_false_iff_ne.mpr hn
      cases hs : splitPoint (b :: xs)
      simpa [finish, remainder, sourceParts, DecimalStep114.unsignedBytes, hn, hsign, hs] using hv

theorem exact_source_parts (bytes : List U8) :
    DecimalCoefficientModel117.parseModel bytes = some (sourceParts bytes) ↔ legacyGate bytes := by
  constructor
  · intro h
    exact (DecimalGateBridge118.parse_legacy_gate bytes).mp (by simp [h])
  · intro h
    have hg := (DecimalGateBridge118.parse_legacy_gate bytes).mpr h
    cases hs : DecimalCoefficientModel117.parseModel bytes with
    | none => simp [hs] at hg
    | some out =>
      exact congrArg some (parse_finish bytes out hs)

theorem generated_source_parts (text : Str) :
    ∃ r, decimal_coefficient.parse_coefficient text = ok r ∧
      (r.map partsView = some (sourceParts text.val) ↔ legacyGate text.val) ∧
      (r = none ↔ ¬ legacyGate text.val) := by
  obtain ⟨r, hr, hm⟩ := DecimalCoefficientModel117.text_exact text
  refine ⟨r, hr, hm ▸ exact_source_parts text.val, ?_⟩
  have hp := congrArg Option.isSome hm
  simp only [Option.isSome_map] at hp
  rw [← DecimalGateBridge118.parse_legacy_gate, ← hp]
  cases r <;> simp

#print axioms DecimalPayload119.exact_source_parts
#print axioms DecimalPayload119.generated_source_parts

end DecimalPayload119
