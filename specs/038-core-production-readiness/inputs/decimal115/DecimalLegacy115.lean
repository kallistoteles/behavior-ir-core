module
public import DecimalStep114
@[expose] public section
open Aeneas Aeneas.Std Result

namespace DecimalLegacy115
open DecimalStep114

def IsDigit (b : U8) : Prop := 48 ≤ b.val ∧ b.val ≤ 57

def isZero (b : U8) : Bool := b.val == 48

def Digits (xs : List U8) : Prop := ∀ b ∈ xs, IsDigit b

def Group (prior : Bool) (xs : List U8) : Prop :=
  (prior = true ∨ xs ≠ []) ∧ Digits xs

def splitPoint : List U8 → List U8 × Option (List U8)
  | [] => ([], none)
  | b :: rest =>
    if b.val = 46 then ([], some rest)
    else let (left, right) := splitPoint rest; (b :: left, right)

def width (previous : Nat) (xs : List U8) : Nat :=
  if previous = 0 then (xs.dropWhile isZero).length else previous + xs.length

def tailSyntax : Option (List U8) → Prop
  | none => True
  | some xs => Group false xs

def beforeSpec (s : State) (parts : List U8 × Option (List U8)) : Prop :=
  Group s.lastDigit parts.1 ∧ tailSyntax parts.2 ∧
  width s.significant (parts.1 ++ parts.2.getD []) ≤ 28 ∧
  s.fractional + (parts.2.getD []).length ≤ 28

def afterSpec (s : State) (xs : List U8) : Prop :=
  Group s.lastDigit xs ∧ width s.significant xs ≤ 28 ∧
  s.fractional + xs.length ≤ 28

def suffixSpec (s : State) (xs : List U8) : Prop :=
  if s.afterPoint then afterSpec s xs else beforeSpec s (splitPoint xs)

private theorem width_ge (n : Nat) (xs : List U8) : n ≤ width n xs := by
  by_cases h : n = 0 <;> simp [width, h]

private theorem width_cons (n : Nat) (x : U8) (xs : List U8) :
    width n (x :: xs) =
      width (n + (if n = 0 ∧ x.val = 48 then 0 else 1)) xs := by
  by_cases hn : n = 0
  · subst n
    by_cases hz : x.val = 48
    · simp [width, hz, isZero]
    · simp [width, hz, isZero]
      omega
  · simp [width, hn]
    omega

private theorem digits_cons (x : U8) (xs : List U8) :
    Digits (x :: xs) ↔ IsDigit x ∧ Digits xs := by
  simp [Digits]

private theorem groups_cons (p : Bool) (x : U8) (xs : List U8) (hd : IsDigit x) :
    Group p (x :: xs) ↔ Group true xs := by
  simp [Group, digits_cons, hd]

private theorem suffix_bounded (s : State) (xs : List U8) (h : suffixSpec s xs) :
    s.significant ≤ 28 ∧ s.fractional ≤ 28 := by
  by_cases hp : s.afterPoint = true
  · simp only [suffixSpec, ite_eq_left hp, afterSpec] at h
    exact ⟨le_trans (width_ge _ _) h.2.1, by omega⟩
  · simp only [suffixSpec, ite_eq_right hp, beforeSpec] at h
    exact ⟨le_trans (width_ge _ _) h.2.2.1, by omega⟩

private def digitStep (s : State) (x : U8) : State :=
  { s with
    significant := s.significant + (if s.significant = 0 ∧ x.val = 48 then 0 else 1)
    fractional := s.fractional + (if s.afterPoint then 1 else 0)
    lastDigit := true }

private theorem digit_spec (s : State) (x : U8) (xs : List U8) (hd : IsDigit x) :
    suffixSpec s (x :: xs) ↔ suffixSpec (digitStep s x) xs := by
  have hn : x.val ≠ 46 := by unfold IsDigit at hd; omega
  by_cases hp : s.afterPoint = true
  · simp only [suffixSpec, digitStep, ite_eq_left hp, afterSpec, groups_cons _ _ _ hd,
      List.length_cons, width_cons]
    rw [show s.fractional + (xs.length + 1) = s.fractional + 1 + xs.length by omega]
  · cases h : splitPoint xs with
    | mk left right =>
      simp only [suffixSpec, digitStep, ite_eq_right hp, splitPoint, ite_eq_right hn, h,
        beforeSpec, groups_cons _ _ _ hd, List.cons_append, width_cons, Nat.add_zero]

private theorem dot_spec (s : State) (x : U8) (xs : List U8)
    (hx : x.val = 46) (hp : s.afterPoint = false) (hl : s.lastDigit = true) :
    suffixSpec s (x :: xs) ↔
      suffixSpec { s with afterPoint := true, lastDigit := false } xs := by
  simp [suffixSpec, hp, hx, hl, splitPoint, beforeSpec, afterSpec, tailSyntax, Group, Digits]

private theorem invalid_spec (s : State) (x : U8) (xs : List U8)
    (hn : ¬ IsDigit x) (h : ¬(x.val = 46 ∧ s.lastDigit = true ∧ s.afterPoint = false)) :
    ¬ suffixSpec s (x :: xs) := by
  by_cases hp : s.afterPoint = true
  · simp [suffixSpec, hp, afterSpec, Group, digits_cons, hn]
  · have hp' : s.afterPoint = false := Bool.eq_false_iff.mpr hp
    by_cases hx : x.val = 46
    · have hl : ¬ s.lastDigit = true := fun hh => h ⟨hx, hh, hp'⟩
      simp [suffixSpec, hp', hx, splitPoint, beforeSpec, Group, hl]
    · cases hs : splitPoint xs with
      | mk left right =>
        simp [suffixSpec, hp', hx, splitPoint, hs, beforeSpec, Group, digits_cons, hn]

theorem scan_legacy (s : State) (xs : List U8)
    (hs : s.significant ≤ 28) (hf : s.fractional ≤ 28) :
    scan s xs = true ↔ suffixSpec s xs := by
  induction xs generalizing s with
  | nil =>
    have hw : width s.significant [] ≤ 28 := by
      by_cases h : s.significant = 0 <;> simp [width, h, hs]
    cases hp : s.afterPoint <;>
      simp [scan, suffixSpec, hp, afterSpec, beforeSpec, splitPoint, tailSyntax,
        Group, Digits, hw, hf]
  | cons x xs ih =>
    by_cases hd : IsDigit x
    · let t := digitStep s x
      have ha : advance s x.val =
          (if t.significant ≤ 28 ∧ t.fractional ≤ 28 then some t else none) := by
        have h : 48 ≤ x.val ∧ x.val ≤ 57 := hd
        simp only [advance, ite_eq_left h]
        rfl
      rw [scan, ha, digit_spec s x xs hd]
      by_cases hg : t.significant ≤ 28 ∧ t.fractional ≤ 28
      · rw [ite_eq_left hg]
        exact ih t hg.1 hg.2
      · rw [ite_eq_right hg]
        have hn : ¬ suffixSpec t xs := fun h => hg (suffix_bounded t xs h)
        simpa only [Bool.false_eq_true, false_iff] using hn
    · by_cases hg : x.val = 46 ∧ s.lastDigit = true ∧ s.afterPoint = false
      · have hd' : ¬(48 ≤ x.val ∧ x.val ≤ 57) := hd
        rw [scan, dot_spec s x xs hg.1 hg.2.2 hg.2.1]
        simp only [advance, ite_eq_right hd', ite_eq_left hg]
        exact ih _ hs hf
      · have hd' : ¬(48 ≤ x.val ∧ x.val ≤ 57) := hd
        simp only [scan, advance, ite_eq_right hd', ite_eq_right hg]
        have hn := invalid_spec s x xs hd hg
        simp [hn]

/-- A direct specification of the checks before the numeric decoder. -/
def legacyBody (xs : List U8) : Prop :=
  let (whole, fraction) := splitPoint xs
  Group false whole ∧ tailSyntax fraction ∧
    ((whole ++ fraction.getD []).dropWhile isZero).length ≤ 28 ∧
    (fraction.getD []).length ≤ 28

def legacyGate (bytes : List U8) : Prop :=
  legacyBody (bytes.drop (if bytes.head?.any (fun b => b.val == 45) then 1 else 0))

theorem accepts_legacy (bytes : List U8) :
    accepts bytes = true ↔ legacyGate bytes := by
  have h := scan_legacy ⟨0, 0, false, false⟩ (unsignedBytes bytes) (by decide) (by decide)
  have he : bytes.drop (if bytes.head?.any (fun b => b.val == 45) then 1 else 0) =
      unsignedBytes bytes := by
    cases bytes with
    | nil => rfl
    | cons x xs =>
      by_cases hx : x.val = 45 <;> simp [unsignedBytes, hx]
  rw [legacyGate, he, accepts, h]
  cases hs : splitPoint (unsignedBytes bytes) with
  | mk whole fraction =>
    simp [suffixSpec, beforeSpec, legacyBody, hs, width]

theorem generated_text_legacy (text : Str) :
    decimal_text_gate.accepts_decimal_text text = ok true ↔ legacyGate text.val := by
  rw [text_exact, Result.ok.injEq, accepts_legacy]

end DecimalLegacy115
