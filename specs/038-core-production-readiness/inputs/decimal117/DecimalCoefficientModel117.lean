module
public import DecimalCoefficientStep117
public import AsciiHelpers101Support
@[expose] public section
open Aeneas Aeneas.Std Result
open decimal_coefficient

namespace DecimalCoefficientModel117

structure State where
  magnitude : Nat
  scale : Nat
  afterPoint : Bool
  lastDigit : Bool

abbrev State.ofScan (s : Scan) : State :=
  ⟨s.magnitude.val, s.scale.val, s.after_point, s.last_was_digit⟩

abbrev partsView (p : Parts) : Nat × Nat × Bool :=
  (p.magnitude.val, p.scale.val, p.negative)

def modelAdvance (s : State) (b : Nat) : Option State :=
  if 48 ≤ b ∧ b ≤ 57 then
    let m := s.magnitude * 10 + (b - 48)
    let f := s.scale + (if s.afterPoint then 1 else 0)
    if m < 10^28 ∧ f ≤ 28 then some { s with magnitude := m, scale := f, lastDigit := true }
    else none
  else if b = 46 ∧ s.lastDigit = true ∧ s.afterPoint = false then
    some { s with afterPoint := true, lastDigit := false }
  else none

private theorem nextBounded (s t : State) (x : Nat)
    (hs : s.magnitude < 10^28) (hf : s.scale ≤ 28)
    (h : modelAdvance s x = some t) : t.magnitude < 10^28 ∧ t.scale ≤ 28 := by
  by_cases hd : 48 ≤ x ∧ x ≤ 57
  · let m := s.magnitude * 10 + (x - 48)
    let f := s.scale + (if s.afterPoint then 1 else 0)
    simp only [modelAdvance, ite_eq_left hd] at h
    change (if m < 10^28 ∧ f ≤ 28 then some (⟨m, f, s.afterPoint, true⟩ : State) else none) = some t at h
    by_cases hmf : m < 10^28 ∧ f ≤ 28
    · rw [ite_eq_left hmf] at h
      cases h
      exact hmf
    · rw [ite_eq_right hmf] at h
      contradiction
  · simp only [modelAdvance, ite_eq_right hd] at h
    split at h
    · cases h
      exact ⟨hs, hf⟩
    · contradiction

theorem advance_exact (s : Scan) (b : U8)
    (hm : s.magnitude.val < 10^28) (hf : s.scale.val ≤ 28) :
    ∃ r, Scan.advance s b = ok r ∧ r.map State.ofScan = modelAdvance (State.ofScan s) b.val := by
  by_cases hd : 48 ≤ b.val ∧ b.val ≤ 57
  · obtain ⟨m, f, hmv, hfv, hr⟩ := DecimalCoefficientStep117.digit_exact s b hm hf hd
    rw [hr]
    have hmodel : modelAdvance (State.ofScan s) b.val =
        (if m.val < 10^28 ∧ f.val ≤ 28 then
          some (⟨m.val,f.val,s.after_point,true⟩ : State) else none) := by
      unfold modelAdvance
      rw [ite_eq_left hd]
      dsimp only [State.ofScan]
      rw [← hmv, ← hfv]
    rw [hmodel]
    split <;> exact ⟨_, rfl, rfl⟩
  · have hlo : (48#u8 ≤ b) ↔ 48 ≤ b.val := by scalar_tac
    have hhi : (b ≤ 57#u8) ↔ b.val ≤ 57 := by scalar_tac
    have hdot : (b = 46#u8) ↔ b.val = 46 := by scalar_tac
    by_cases hl : 48#u8 ≤ b
    · have hhh : ¬ b ≤ 57#u8 := fun h => hd ⟨hlo.mp hl,hhi.mp h⟩
      have hnd : b ≠ 46#u8 := by
        intro h
        exact (by decide : ¬ 48 ≤ (46#u8 : U8).val) (h ▸ hlo.mp hl)
      refine ⟨none, ?_, ?_⟩
      · simp only [Scan.advance, ite_eq_left hl, ite_eq_right hhh]
        split
        · exact False.elim (hnd (by decide))
        · rfl
      · simp [modelAdvance, hd, ← hdot, hnd]
    · simp only [Scan.advance, ite_eq_right hl]
      split
      · have hv : (46#8#uscalar : U8).val = 46 := by decide
        simp only [modelAdvance, hv, true_and]
        by_cases hp : s.after_point = true <;> by_cases hlast : s.last_was_digit = true
        · exact ⟨none, by simp [hp, hlast], by simp [hp]⟩
        · exact ⟨none, by simp [hlast], by simp [hlast]⟩
        · have hb : s.after_point = false := Bool.eq_false_iff.mpr hp
          exact ⟨some { s with after_point := true, last_was_digit := false },
            by simp [hp, hlast], by simp [hlast, hb, State.ofScan]⟩
        · exact ⟨none, by simp [hlast], by simp [hlast]⟩
      · rename_i h
        refine ⟨none,rfl,?_⟩
        have hn : b ≠ 46#u8 := fun e => h e
        simp [modelAdvance, hd, ← hdot, hn]

def modelScan (negative : Bool) (s : State) : List U8 → Option (Nat × Nat × Bool)
  | [] => if s.lastDigit then some (s.magnitude,s.scale,negative) else none
  | b :: rest =>
    match modelAdvance s b.val with
    | none => none
    | some next => modelScan negative next rest

private theorem add_total (x y : Usize) (h : x.val + y.val ≤ Usize.max) :
    ∃ z, x + y = ok z ∧ z.val = x.val + y.val := by
  let z : Usize := ⟨x.val + y.val, by scalar_tac⟩
  exact ⟨z, AsciiHelpers101.add_exact x y z h rfl, rfl⟩

theorem loop_exact (bytes : Slice U8) (negative : Bool) (xs : List U8) (i : Usize) (s : Scan)
    (hxs : bytes.val.drop i.val = xs)
    (hm : s.magnitude.val < 10^28) (hf : s.scale.val ≤ 28) :
    ∃ r, parse_bytes_loop bytes negative i s = ok r ∧
      r.map partsView = modelScan negative (State.ofScan s) xs := by
  induction xs generalizing i s with
  | nil =>
    have hn : bytes.val.length ≤ i.val := by
      have h := congrArg List.length hxs
      simp only [List.length_drop, List.length_nil] at h
      omega
    have hc : ¬ i < Slice.len bytes := by scalar_tac
    unfold parse_bytes_loop
    rw [loop.eq_1]
    simp only [parse_bytes_loop.body, ite_eq_right hc, modelScan]
    by_cases hlast : s.last_was_digit = true
    · exact ⟨some { magnitude := s.magnitude, scale := s.scale, negative },
        by simp [hlast], by simp [hlast]⟩
    · exact ⟨none,by simp [hlast],by simp [hlast]⟩
  | cons x xs ih =>
    have hlength : i.val < bytes.val.length := by
      have h := congrArg List.length hxs
      simp only [List.length_drop, List.length_cons] at h
      omega
    have hc : i < Slice.len bytes := by scalar_tac
    have hv := List.drop_eq_getElem_cons hlength
    rw [hxs, List.cons.injEq] at hv
    have hget : Slice.index_usize bytes i = ok x := by
      apply AsciiHelpers101.eq_ok_of_spec
      apply WP.spec_mono (Slice.index_usize_spec bytes i hlength)
      intro y hy
      exact hy.trans hv.1.symm
    obtain ⟨v, hstep, hrel⟩ := advance_exact s x hm hf
    unfold parse_bytes_loop
    rw [loop.eq_1]
    simp only [parse_bytes_loop.body, ite_eq_left hc, hget, Std.bind_ok, hstep, modelScan, ← hrel]
    cases v with
    | none => exact ⟨none, by simp only [Std.bind_ok], rfl⟩
    | some t =>
      have ht := nextBounded (State.ofScan s) (State.ofScan t) x.val hm hf hrel.symm
      have hinc : i.val + (1#usize : Usize).val ≤ Usize.max := by
        have := bytes.property
        scalar_tac
      obtain ⟨j, hj, hjv⟩ := add_total i 1#usize hinc
      have hrest : bytes.val.drop j.val = xs := by simpa [hjv] using hv.2.symm
      simp only [hj, Std.bind_ok]
      exact ih j t hrest ht.1 ht.2

def parseModel : List U8 → Option (Nat × Nat × Bool)
  | [] => none
  | b :: rest =>
    if b.val = 45 then modelScan true ⟨0,0,false,false⟩ rest
    else modelScan false ⟨0,0,false,false⟩ (b :: rest)

theorem bytes_exact (s : Slice U8) :
    ∃ r, parse_bytes s = ok r ∧ r.map partsView = parseModel s.val := by
  simp only [parse_bytes, Aeneas.Std.core.slice.Slice.is_empty, Std.bind_ok]
  cases h : s.val with
  | nil =>
    have hn : s.length = 0 := by simp [Slice.length,h]
    simp only [hn, decide_true, ite_true, Std.bind_ok, Bool.false_eq_true, ite_false, parseModel]
    have hs : s.val.drop (0#usize : Usize).val = [] := by simpa using h
    exact loop_exact s false [] 0#usize ⟨0#u128,0#u32,false,false⟩ hs (by decide) (by decide)
  | cons x xs =>
    have hpos : 0 < s.val.length := by simp [h]
    have hn : s.length ≠ 0 := by simpa [Slice.length] using Nat.ne_of_gt hpos
    have hx : Slice.index_usize s 0#usize = ok x := by
      apply AsciiHelpers101.eq_ok_of_spec
      apply WP.spec_mono (Slice.index_usize_spec s 0#usize hpos)
      intro y hy
      simpa [h] using hy
    simp only [hn, decide_false, Bool.false_eq_true, ite_false, hx, Std.bind_ok, is_minus, parseModel]
    have he : x = 45#u8 ↔ x.val = 45 := by scalar_tac
    by_cases ht : x = 45#u8
    · simp only [ht, decide_true, ite_true, Std.bind_ok]
      have hs : s.val.drop (1#usize : Usize).val = xs := by simp [h]
      exact loop_exact s true xs 1#usize ⟨0#u128,0#u32,false,false⟩ hs (by decide) (by decide)
    · simp only [ht, decide_false, Bool.false_eq_true, ite_false, Std.bind_ok, ite_eq_right (mt he.mpr ht)]
      have hs : s.val.drop (0#usize : Usize).val = x :: xs := by simpa using h
      exact loop_exact s false (x::xs) 0#usize ⟨0#u128,0#u32,false,false⟩ hs (by decide) (by decide)

theorem text_exact (s : Str) :
    ∃ r, parse_coefficient s = ok r ∧ r.map partsView = parseModel s.val := by
  have hb : decimal_coefficient.core.str.Str.as_bytes s = ok (s : Slice U8) := rfl
  unfold parse_coefficient
  rw [hb]
  erw [Std.bind_ok]
  exact bytes_exact s

#print axioms DecimalCoefficientModel117.advance_exact
#print axioms DecimalCoefficientModel117.loop_exact
#print axioms DecimalCoefficientModel117.bytes_exact
#print axioms DecimalCoefficientModel117.text_exact

end DecimalCoefficientModel117
