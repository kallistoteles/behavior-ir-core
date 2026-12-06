module
public import DecimalTextGate.Funs
public import AsciiHelpers101Support
@[expose] public section
open Aeneas Aeneas.Std Result
open decimal_text_gate

namespace DecimalStep114

structure State where
  significant : Nat
  fractional : Nat
  afterPoint : Bool
  lastDigit : Bool

abbrev State.ofScan (s : Scan) : State :=
  ⟨s.significant.val, s.fractional.val, s.has_dot, s.previous_is_digit⟩

def advance (s : State) (byte : Nat) : Option State :=
  if 48 ≤ byte ∧ byte ≤ 57 then
    let significant := s.significant + (if s.significant = 0 ∧ byte = 48 then 0 else 1)
    let fractional := s.fractional + (if s.afterPoint then 1 else 0)
    if significant ≤ 28 ∧ fractional ≤ 28 then
      some { s with significant, fractional, lastDigit := true }
    else none
  else if byte = 46 ∧ s.lastDigit = true ∧ s.afterPoint = false then
    some { s with afterPoint := true, lastDigit := false }
  else none

private theorem add_total (x y : Usize) (h : x.val + y.val ≤ Usize.max) :
    ∃ z, x + y = ok z ∧ z.val = x.val + y.val := by
  let z : Usize := ⟨x.val + y.val, by scalar_tac⟩
  exact ⟨z, AsciiHelpers101.add_exact x y z h rfl, rfl⟩

theorem advance_exact (s : Scan) (x : U8)
    (hs : s.significant.val ≤ 28) (hf : s.fractional.val ≤ 28) :
    ∃ r, Scan.advance s x = ok r ∧ r.map State.ofScan = advance (State.ofScan s) x.val := by
  have hsc : (48#u8 ≤ x) ↔ 48 ≤ x.val := by scalar_tac
  have hsd : (x ≤ 57#u8) ↔ x.val ≤ 57 := by scalar_tac
  have hxz : (x = 48#u8) ↔ x.val = 48 := by scalar_tac
  have hsz : (s.significant = 0#usize) ↔ s.significant.val = 0 := by scalar_tac
  have hd : (x = 46#u8) ↔ x.val = 46 := by scalar_tac
  have hmax : 29 ≤ Usize.max := by scalar_tac
  by_cases hlo : 48#u8 ≤ x
  · by_cases hhi : x ≤ 57#u8
    · let i : Usize := if s.significant.val = 0 ∧ x.val = 48 then 0#usize else 1#usize
      let j : Usize := if s.has_dot then 1#usize else 0#usize
      have hi : i.val = (if s.significant.val = 0 ∧ x.val = 48 then 0 else 1) := by
        dsimp [i]
        split <;> simp
      have hj : j.val = (if s.has_dot then 1 else 0) := by
        dsimp [j]
        split <;> simp
      obtain ⟨a, ha, hav⟩ := add_total s.significant i (by rw [hi]; split <;> omega)
      obtain ⟨b, hb, hbv⟩ := add_total s.fractional j (by rw [hj]; split <;> omega)
      have hr : (if s.significant != 0#usize then ok 1#usize
          else if x != 48#u8 then ok 1#usize else ok 0#usize) = ok i := by
        by_cases h₁ : s.significant = 0#usize <;> by_cases h₂ : x = 48#u8 <;>
          simp [i, h₁, h₂, ← hxz, ← hsz]
      have hq : (if s.has_dot then ok 1#usize else ok 0#usize) = ok j := by
        by_cases hp : s.has_dot = true <;> simp [j, hp]
      have he1 : (a > MAX_DIGITS) ↔ 28 < a.val := by
        unfold MAX_DIGITS
        scalar_tac
      have he2 : (b > MAX_DIGITS) ↔ 28 < b.val := by
        unfold MAX_DIGITS
        scalar_tac
      simp only [Scan.advance, ite_eq_left hlo, ite_eq_left hhi, hr, hq, Std.bind_ok, ha, hb, he1, he2]
      have hDigit : 48 ≤ x.val ∧ x.val ≤ 57 := ⟨hsc.mp hlo, hsd.mp hhi⟩
      have hm : advance (State.ofScan s) x.val =
          (if a.val ≤ 28 ∧ b.val ≤ 28 then
            some ⟨a.val, b.val, s.has_dot, true⟩ else none) := by
        unfold advance
        rw [ite_eq_left hDigit]
        dsimp only [State.ofScan]
        rw [← hi, ← hj, ← hav, ← hbv]
      rw [hm]
      by_cases hbnd : a.val ≤ 28 ∧ b.val ≤ 28
      · rw [ite_eq_left hbnd, ite_eq_right (Nat.not_lt_of_ge hbnd.1),
            ite_eq_right (Nat.not_lt_of_ge hbnd.2)]
        exact ⟨_, rfl, rfl⟩
      · rw [ite_eq_right hbnd]
        refine ⟨none, ?_, rfl⟩
        by_cases hal : a.val ≤ 28
        · have hbl : ¬ b.val ≤ 28 := fun h => hbnd ⟨hal, h⟩
          rw [ite_eq_right (Nat.not_lt_of_ge hal), ite_eq_left (Nat.lt_of_not_ge hbl)]
        · rw [ite_eq_left (Nat.lt_of_not_ge hal)]
    · have hnot : ¬ (48 ≤ x.val ∧ x.val ≤ 57) := fun h => hhi (hsd.mpr h.2)
      have hx : x ≠ 46#u8 := by
        intro he
        exact (by decide : ¬ 48 ≤ (46#u8 : U8).val) (he ▸ hsc.mp hlo)
      refine ⟨none, ?_, ?_⟩
      · simp only [Scan.advance, ite_eq_left hlo, ite_eq_right hhi]
        split
        · exact False.elim (hx (by decide))
        · rfl
      · simp [advance, hnot, ← hd, hx]
  · have hnot : ¬ (48 ≤ x.val ∧ x.val ≤ 57) := fun h => hlo (hsc.mpr h.1)
    simp only [Scan.advance, ite_eq_right hlo]
    split
    · have hvalue : (46#8#uscalar : U8).val = 46 := by decide
      simp only [advance, hvalue, true_and]
      by_cases hp : s.has_dot = true <;> by_cases hl : s.previous_is_digit = true
      · exact ⟨none, by simp [hp, hl], by simp [hp]⟩
      · exact ⟨none, by simp [hl], by simp [hl]⟩
      · have hb : s.has_dot = false := Bool.eq_false_iff.mpr hp
        exact ⟨some { s with has_dot := true, previous_is_digit := false },
          by simp [hp, hl], by simp [hl, hb, State.ofScan]⟩
      · exact ⟨none, by simp [hl], by simp [hl]⟩
    · rename_i he
      refine ⟨none, rfl, ?_⟩
      have hx : x ≠ 46#u8 := fun h => he h
      simp [advance, hnot, ← hd, hx]

def scan (s : State) : List U8 → Bool
  | [] => s.lastDigit
  | byte :: rest =>
    match advance s byte.val with
    | none => false
    | some next => scan next rest

private theorem next_bounded (s t : State) (x : Nat)
    (hs : s.significant ≤ 28) (hf : s.fractional ≤ 28)
    (hr : advance s x = some t) : t.significant ≤ 28 ∧ t.fractional ≤ 28 := by
  by_cases hd : 48 ≤ x ∧ x ≤ 57
  · let a := s.significant + (if s.significant = 0 ∧ x = 48 then 0 else 1)
    let b := s.fractional + (if s.afterPoint then 1 else 0)
    simp only [advance, ite_eq_left hd] at hr
    change (if a ≤ 28 ∧ b ≤ 28 then some (⟨a, b, s.afterPoint, true⟩ : State) else none) = some t at hr
    by_cases h : a ≤ 28 ∧ b ≤ 28
    · rw [ite_eq_left h] at hr
      cases hr
      exact h
    · rw [ite_eq_right h] at hr
      contradiction
  · simp only [advance, ite_eq_right hd] at hr
    split at hr
    · cases hr
      exact ⟨hs, hf⟩
    · contradiction

theorem loop_exact (bytes : Slice U8) (xs : List U8) (i : Usize) (s : Scan)
    (hxs : bytes.val.drop i.val = xs)
    (hs : s.significant.val ≤ 28) (hf : s.fractional.val ≤ 28) :
    accepts_decimal_bytes_loop bytes i s = ok (scan (State.ofScan s) xs) := by
  induction xs generalizing i s with
  | nil =>
    have hn : bytes.val.length ≤ i.val := by
      have := congrArg List.length hxs
      simp only [List.length_drop, List.length_nil] at this
      omega
    have hc : ¬ i < Slice.len bytes := by scalar_tac
    unfold accepts_decimal_bytes_loop
    rw [loop.eq_1]
    simp [accepts_decimal_bytes_loop.body, hc, scan]
  | cons x xs ih =>
    have hlength : i.val < bytes.val.length := by
      have := congrArg List.length hxs
      simp only [List.length_drop, List.length_cons] at this
      omega
    have hc : i < Slice.len bytes := by scalar_tac
    have hv := List.drop_eq_getElem_cons hlength
    rw [hxs, List.cons.injEq] at hv
    have hget : Slice.index_usize bytes i = ok x := by
      apply AsciiHelpers101.eq_ok_of_spec
      apply WP.spec_mono (Slice.index_usize_spec bytes i hlength)
      intro y hy
      exact hy.trans hv.1.symm
    obtain ⟨r, hr, hrel⟩ := advance_exact s x hs hf
    unfold accepts_decimal_bytes_loop
    rw [loop.eq_1]
    simp only [accepts_decimal_bytes_loop.body, ite_eq_left hc, hget, Std.bind_ok, hr, scan, ← hrel]
    cases r with
    | none => simp only [Option.map_none, Std.bind_ok]
    | some t =>
      have ht := next_bounded (State.ofScan s) (State.ofScan t) x.val hs hf hrel.symm
      have hinc : i.val + (1#usize : Usize).val ≤ Usize.max := by
        have := bytes.property
        scalar_tac
      obtain ⟨j, hj, hjv⟩ := add_total i 1#usize hinc
      have hrest : bytes.val.drop j.val = xs := by simpa [hjv] using hv.2.symm
      simp only [hj, Std.bind_ok]
      exact ih j t hrest ht.1 ht.2

def unsignedBytes : List U8 → List U8
  | [] => []
  | first :: rest => if first.val = 45 then rest else first :: rest

def accepts (bytes : List U8) : Bool :=
  scan ⟨0, 0, false, false⟩ (unsignedBytes bytes)

theorem bytes_exact (s : Slice U8) :
    accepts_decimal_bytes s = ok (accepts s.val) := by
  simp only [accepts_decimal_bytes, Aeneas.Std.core.slice.Slice.is_empty, Std.bind_ok]
  cases h : s.val with
  | nil =>
    have hzero : s.length = 0 := by simp [Slice.length, h]
    simp only [hzero, decide_true, ite_true, Std.bind_ok]
    apply loop_exact
    · simpa [unsignedBytes] using h
    · decide
    · decide
  | cons x xs =>
    have hb : 0 < s.val.length := by simp [h]
    have hn : s.length ≠ 0 := by simpa [Slice.length] using Nat.ne_of_gt hb
    have hx : Slice.index_usize s 0#usize = ok x := by
      apply AsciiHelpers101.eq_ok_of_spec
      apply WP.spec_mono (Slice.index_usize_spec s 0#usize hb)
      intro y hy
      simpa [h] using hy
    simp only [hn, decide_false, Bool.false_eq_true, ite_false, hx, Std.bind_ok]
    have hm : x = 45#u8 ↔ x.val = 45 := by scalar_tac
    by_cases he : x = 45#u8
    · have h45 : (45#u8 : U8).val = 45 := rfl
      simp only [he, ite_true, Std.bind_ok, accepts, unsignedBytes, h45]
      apply loop_exact
      · simp [h]
      · decide
      · decide
    · simp only [ite_eq_right he, Std.bind_ok, accepts, unsignedBytes, ite_eq_right (mt hm.mpr he)]
      apply loop_exact
      · simpa using h
      · decide
      · decide

theorem text_exact (s : Str) :
    accepts_decimal_text s = ok (accepts s.val) := by
  have hb : decimal_text_gate.core.str.Str.as_bytes s = ok (s : Slice U8) := rfl
  unfold accepts_decimal_text
  rw [hb]
  erw [Std.bind_ok]
  exact bytes_exact s

end DecimalStep114
