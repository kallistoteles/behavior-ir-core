module
public import BehaviorCore.Funs
public import AsciiHelpers101Support
public import Init.Data.List.Find
@[expose] public section
open Aeneas Aeneas.Std Result Error
namespace AsciiHelpers102

abbrev dot :=
  behavior_core.decimal.ascii_decimal_parts.closure.Insts.CoreOpsFunctionFnMutTupleShared0U8Bool

theorem position_loop_exact :
    ∀ (slice : Slice U8) (xs : List U8) (i : Nat) (n : Usize),
      n.val + xs.length ≤ Usize.max →
      ∃ (o : Option Usize) (it : core.slice.iter.Iter U8),
        AsciiHelpers101.positionLoop dot slice xs i n () = ok (o, it) ∧
        o.map (fun v => v.val) =
          (if xs.idxOf (46#u8) < xs.length then some (n.val + xs.idxOf (46#u8)) else none) ∧
        it.slice = slice ∧ it.i = i + min (xs.idxOf (46#u8) + 1) xs.length := by
  intro slice xs
  have total : ∀ {α : Type} (m : Result α) (p : α → Prop), WP.spec m p →
      ∃ z, m = ok z ∧ p z := by
    intro α m p h
    cases m using Result.cases with
    | ret z => exact ⟨z, rfl, (WP.spec_ok z).mp h⟩
    | vis e k => exact False.elim ((WP.spec_vis e k).mp h)
    | div => exact False.elim (WP.spec_div.mp h)
  have increment (n : Usize) (h : n.val + 1 ≤ Usize.max) :
      ∃ z : Usize, n + 1#usize = ok z ∧ z.val = n.val + 1 := by
    have hs := Usize.add_spec (x := n) (y := 1#usize) (by simpa using h)
    obtain ⟨z, hz, hv⟩ := total _ _ hs
    exact ⟨z, hz, by simpa using hv⟩
  induction xs with
  | nil =>
    intro i n h
    exact ⟨none, { slice, i }, rfl, by simp, rfl, by simp⟩
  | cons x xs ih =>
    intro i n h
    by_cases hx : x = 46#u8
    · subst x
      refine ⟨some n, { slice, i := i + 1 }, ?_, ?_, rfl, ?_⟩
      · simp [AsciiHelpers101.positionLoop, dot,
          behavior_core.decimal.ascii_decimal_parts.closure.Insts.CoreOpsFunctionFnMutTupleShared0U8Bool.call_mut]
      · simp
      · simp
    · have hinc : n.val + 1 ≤ Usize.max := by simp only [List.length_cons] at h; omega
      obtain ⟨n', hadd, hn'⟩ := increment n hinc
      have hnext : n'.val + xs.length ≤ Usize.max := by simp only [List.length_cons] at h; omega
      obtain ⟨o, it, hr, ho, hs, hi⟩ := ih (i + 1) n' hnext
      refine ⟨o, it, ?_, ?_, hs, ?_⟩
      · simp [AsciiHelpers101.positionLoop, dot,
          behavior_core.decimal.ascii_decimal_parts.closure.Insts.CoreOpsFunctionFnMutTupleShared0U8Bool.call_mut,
          hx, hadd, hr]
      · simpa [List.idxOf_cons, hx, hn', Nat.add_assoc, Nat.add_comm, Nat.add_left_comm] using ho
      · simp only [List.idxOf_cons, beq_iff_eq, hx, ↓reduceIte, List.length_cons]
        rw [hi]
        omega

theorem position_exact :
    ∀ (it : core.slice.iter.Iter U8),
      ∃ (o : Option Usize) (next : core.slice.iter.Iter U8),
        core.slice.iter.Iter.Insts.CoreIterTraitsIteratorIteratorSharedAT.position dot it () =
          ok (o, next) ∧
        o.map (fun v => v.val) =
          (if (it.slice.val.drop it.i).idxOf (46#u8) < (it.slice.val.drop it.i).length
           then some ((it.slice.val.drop it.i).idxOf (46#u8)) else none) ∧
        next.slice = it.slice ∧
        next.i = it.i + min ((it.slice.val.drop it.i).idxOf (46#u8) + 1)
          (it.slice.val.drop it.i).length := by
  intro it
  have h : (0#usize).val + (it.slice.val.drop it.i).length ≤ Usize.max := by
    have hs := it.slice.property
    have hd : (it.slice.val.drop it.i).length ≤ it.slice.val.length := by simp
    simpa using Nat.le_trans hd hs
  obtain ⟨o, next, hr, ho, hs, hi⟩ := position_loop_exact it.slice
    (it.slice.val.drop it.i) it.i 0#usize h
  exact ⟨o, next, hr, by simpa using ho, hs, hi⟩

theorem unsigned_branch :
    ∀ (text : Str), behavior_core.decimal.ascii_decimal_unsigned text =
      (if text.val.head? = some (45#u8) then
        if AsciiHelpers101.boundary text 1 then ok (text.drop (1#usize)) else fail .panic
       else ok text) := by
  intro text
  cases hh : text.val.head? with
  | none =>
    simp [behavior_core.decimal.ascii_decimal_unsigned, core.str.Str.as_bytes,
      core.slice.Slice.first, core.option.Option.Insts.CoreCmpPartialEqOption.eq]
    erw [Std.bind_ok (α := Str) (β := Str)]
    simp [hh]
    all_goals exact rfl
  | some b =>
    by_cases hb : b = 45#u8
    · subst b
      simp [behavior_core.decimal.ascii_decimal_unsigned, core.str.Str.as_bytes,
        core.slice.Slice.first, core.option.Option.Insts.CoreCmpPartialEqOption.eq,
        Str.Insts.CoreOpsIndexIndex.index,
        core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index]
      erw [Std.bind_ok (α := Str) (β := Str)]
      simp [hh]
      all_goals exact rfl
    · simp [behavior_core.decimal.ascii_decimal_unsigned, core.str.Str.as_bytes,
        core.slice.Slice.first, core.option.Option.Insts.CoreCmpPartialEqOption.eq, hb]
      erw [Std.bind_ok (α := Str) (β := Str)]
      simp [hh, hb]
      all_goals exact rfl


theorem parts_bytes :
    ∀ (text : Str),
      (do
        let (p, q) ← behavior_core.decimal.ascii_decimal_parts text
        ok (p.val, q.map (fun s => s.val))) =
      (let j := text.val.idxOf (46#u8)
       if j < text.val.length then
         if AsciiHelpers101.boundary text (j + 1) then
           ok (text.val.take j, some (text.val.drop (j + 1)))
         else fail .panic
       else ok (text.val, none)) := by
  intro text
  obtain ⟨o, it, hr, ho, _, _⟩ := position_exact { slice := text, i := 0 }
  simp only [List.drop_zero] at ho
  cases o with
  | none =>
    have hj : ¬ text.val.idxOf (46#u8) < text.val.length := by
      intro h
      simp [h] at ho
    simp [behavior_core.decimal.ascii_decimal_parts, core.str.Str.as_bytes,
      core.slice.Slice.iter, hj]
    erw [Std.bind_ok (α := Str) (β := List U8 × Option (List U8))]
    simp [hr]
  | some index =>
    have hj : text.val.idxOf (46#u8) < text.val.length := by
      by_contra h
      simp [h] at ho
    have hindex : index.val = text.val.idxOf (46#u8) := by simpa [hj] using ho
    have hb : AsciiHelpers101.boundary text index.val = true := by
      simp only [AsciiHelpers101.boundary, hindex]
      split
      · rfl
      · simp [List.getElem?_eq_getElem hj, List.getElem_idxOf hj]
    have hbound : index.val + (1#usize).val ≤ Usize.max := by
      have hs := text.property
      have hn : index.val + 1 ≤ Usize.max := by omega
      simpa using hn
    have hs := Usize.add_spec (x := index) (y := 1#usize) hbound
    have hadd : ∃ next : Usize, index + 1#usize = ok next ∧
        next.val = text.val.idxOf (46#u8) + 1 := by
      generalize he : index + 1#usize = m at hs
      cases m using Result.cases with
      | ret next =>
        refine ⟨next, rfl, ?_⟩
        have hv := (WP.spec_ok next).mp hs
        simpa [hindex] using hv
      | vis e k => exact False.elim ((WP.spec_vis e k).mp hs)
      | div => exact False.elim (WP.spec_div.mp hs)
    obtain ⟨next, hadd, hnext⟩ := hadd
    simp [behavior_core.decimal.ascii_decimal_parts, core.str.Str.as_bytes,
      core.slice.Slice.iter, Str.Insts.CoreOpsIndexIndex.index,
      core.ops.range.RangeToUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
      core.ops.range.RangeFromUsize.Insts.CoreSliceIndexSliceIndexStrStr.index,
      Slice.drop, hj]
    erw [Std.bind_ok (α := Str) (β := List U8 × Option (List U8))]
    have hb' : AsciiHelpers101.boundary text (text.val.idxOf (46#u8)) = true := by
      simpa only [hindex] using hb
    simp [hr, hadd, hindex, hnext, hb']
    erw [Std.bind_ok (α := Str) (β := List U8 × Option (List U8))]
    split
    · erw [Std.bind_ok (α := Str) (β := List U8 × Option (List U8))]
      all_goals simp only [Slice.from_val]
    · erw [Std.bind_fail (α := Str) (β := List U8 × Option (List U8))]

end AsciiHelpers102
