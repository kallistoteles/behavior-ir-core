module
public import DecimalLegacy115
@[expose] public section
open Aeneas Aeneas.Std

namespace DecimalMagnitude117

def accumulate (n : Nat) : List Nat → Nat
  | [] => n
  | d :: ds => accumulate (n * 10 + d) ds

def AllDigits (ds : List Nat) : Prop := ∀ d ∈ ds, d < 10

theorem accumulate_range (ds : List Nat) (n : Nat) (hd : AllDigits ds) :
    n * 10^ds.length ≤ accumulate n ds ∧
      accumulate n ds < (n + 1) * 10^ds.length := by
  induction ds generalizing n with
  | nil => simp [accumulate]
  | cons digit rest ih =>
    have hDigit := hd digit (List.mem_cons_self ..)
    have hRest : AllDigits rest := fun d hm => hd d (List.mem_cons_of_mem _ hm)
    have ⟨hl, hh⟩ := ih (n * 10 + digit) hRest
    simp only [accumulate, List.length_cons, Nat.pow_succ]
    constructor
    · calc
        n * (10^rest.length * 10) = (n * 10) * 10^rest.length := by ac_rfl
        _ ≤ (n * 10 + digit) * 10^rest.length := Nat.mul_le_mul_right _ (by omega)
        _ ≤ accumulate (n * 10 + digit) rest := hl
    · calc
        accumulate (n * 10 + digit) rest < (n * 10 + digit + 1) * 10^rest.length := hh
        _ ≤ ((n + 1) * 10) * 10^rest.length := Nat.mul_le_mul_right _ (by omega)
        _ = (n + 1) * (10^rest.length * 10) := by ac_rfl

theorem drop_zeroes (ds : List Nat) :
    accumulate 0 (ds.dropWhile (· == 0)) = accumulate 0 ds := by
  induction ds with
  | nil => rfl
  | cons d ds ih =>
    by_cases hz : d = 0
    · subst d
      simpa [accumulate] using ih
    · simp [hz]

private theorem no_leading_zero (ds : List Nat) (d : Nat) (tail : List Nat)
    (h : ds.dropWhile (· == 0) = d :: tail) : d ≠ 0 := by
  induction ds with
  | nil => simp at h
  | cons x xs ih =>
    by_cases hz : x = 0
    · exact ih (by simpa [hz] using h)
    · have he : x = d := by simpa [hz] using (List.cons.inj (by simpa [hz] using h)).1
      exact he ▸ hz

theorem magnitude_limit (ds : List Nat) (hd : AllDigits ds) (k : Nat) :
    accumulate 0 ds < 10^k ↔ (ds.dropWhile (· == 0)).length ≤ k := by
  have ht := drop_zeroes ds
  have htrim : AllDigits (ds.dropWhile (· == 0)) :=
    fun d hm => hd d ((List.dropWhile_sublist _).subset hm)
  cases hs : ds.dropWhile (· == 0) with
  | nil =>
    rw [hs] at ht
    simp only [accumulate] at ht
    rw [← ht]
    exact iff_of_true (Nat.pow_pos (by decide)) (Nat.zero_le _)
  | cons d rest =>
    rw [hs] at ht htrim
    have hFirst := no_leading_zero ds d rest hs
    have hRest : AllDigits rest := fun x hm => htrim x (List.mem_cons_of_mem _ hm)
    have hAll := accumulate_range (d :: rest) 0 htrim
    have ⟨hl, _⟩ := accumulate_range rest d hRest
    have hmin : 10^rest.length ≤ accumulate 0 (d::rest) := by
      change 10^rest.length ≤ accumulate (0 * 10 + d) rest
      rw [Nat.zero_mul, Nat.zero_add]
      calc
        10^rest.length = 1 * 10^rest.length := by simp
        _ ≤ d * 10^rest.length := Nat.mul_le_mul_right _ (by omega)
        _ ≤ accumulate d rest := hl
    rw [← ht]
    constructor
    · intro h
      by_contra hn
      have hk : k ≤ rest.length := by simp only [List.length_cons] at hn; omega
      exact (Nat.not_lt_of_ge ((Nat.pow_le_pow_right (by decide) hk).trans hmin)) h
    · intro h
      have boost : 10^(d::rest).length ≤ 10^k := Nat.pow_le_pow_right (by decide) h
      exact lt_of_lt_of_le (by simpa using hAll.2) boost

theorem step_arithmetic_safe (m digit scale : Nat)
    (hm : m < 10^28) (hd : digit < 10) (hs : scale ≤ 28) :
    m * 10 + digit < 2^128 ∧ scale + 1 < 2^32 := by
  constructor <;> omega

theorem accepted_constructor_range (m scale : Nat)
    (hm : m < 10^28) (hs : scale ≤ 28) : m < 2^96 ∧ scale ≤ 28 := by
  exact ⟨lt_trans hm (by decide), hs⟩

theorem short_legacy_range (ds : List Nat) (hd : AllDigits ds)
    (hlen : ds.length ≤ 17) : accumulate 0 ds < 2^64 := by
  have h := (accumulate_range ds 0 hd).2
  simp only [Nat.zero_add, Nat.one_mul] at h
  exact lt_of_lt_of_le h (le_trans (Nat.pow_le_pow_right (by decide) hlen) (by decide))

#print axioms DecimalMagnitude117.magnitude_limit
#print axioms DecimalMagnitude117.step_arithmetic_safe
#print axioms DecimalMagnitude117.accepted_constructor_range
#print axioms DecimalMagnitude117.short_legacy_range

end DecimalMagnitude117
