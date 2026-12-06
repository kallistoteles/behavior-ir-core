module
public import DecoderIndexed.Funs

@[expose] public section

open Aeneas Aeneas.Std Result

namespace DecimalSlice125

/-- Value view of the standard library's `[first, tail @ ..]` pattern. -/
def splitPattern : List U8 → Option (U8 × List U8)
  | [] => none
  | first :: tail => some (first, tail)

private theorem total {α : Type} (m : Result α) (post : α → Prop) (h : WP.spec m post) :
    ∃ r, m = ok r ∧ post r := by
  cases m using Result.cases with
  | ret x => exact ⟨x, rfl, (WP.spec_ok x).mp h⟩
  | vis e k => exact False.elim ((WP.spec_vis e k).mp h)
  | div => exact False.elim (WP.spec_div.mp h)

theorem split_exact (bytes : Slice U8) :
    ∃ r, split_indexed.split_first_indexed bytes = ok r ∧
      r.map (fun x => (x.1, x.2.val)) = splitPattern bytes.val := by
  cases input : bytes.val with
  | nil =>
    have zero : Slice.len bytes = 0#usize := by
      apply UScalar.eq_of_val_eq
      simp [input]
    exact ⟨none, by simp only [split_indexed.split_first_indexed, zero, ite_true], rfl⟩
  | cons head tail =>
    have length : (Slice.len bytes).val = tail.length + 1 := by
      simp [input]
    have nonempty : Slice.len bytes ≠ 0#usize := by
      intro h
      rw [h] at length
      change 0 = tail.length + 1 at length
      omega
    have headBound : (0#usize : Usize).val < bytes.length := by
      simp [Slice.length,input]
    obtain ⟨x, hx, value⟩ := total _ _ (Slice.index_usize_spec bytes 0#usize headBound)
    have first : x = head := by simpa [input] using value
    let range : core.ops.range.Range Usize := ⟨1#usize, Slice.len bytes⟩
    have afterHead : range.start ≤ range.end := by
      change 1 ≤ (Slice.len bytes).val
      rw [length]
      omega
    have within : range.end.val ≤ bytes.length := by
      simp [range]
    obtain ⟨suffix,hs,suffixValue,_⟩ :=
      total _ _ (core.slice.index.SliceIndexRangeUsizeSlice.index.step_spec range bytes afterHead within)
    have tailValue : suffix.val = tail := by
      rw [suffixValue]
      change bytes.val.slice 1 (Slice.len bytes).val = tail
      rw [input,length]
      simp [List.slice]
    refine ⟨some (x,suffix),?_,?_⟩
    · simp only [split_indexed.split_first_indexed, ite_eq_right nonempty, hx, Std.bind_ok]
      change Std.bind (core.slice.index.SliceIndexRangeUsizeSlice.index range bytes)
        (fun s => ok (some (x,s))) = ok (some (x,suffix))
      rw [hs, Std.bind_ok]
    · simp [splitPattern, first, tailValue]

#print axioms DecimalSlice125.split_exact

end DecimalSlice125
