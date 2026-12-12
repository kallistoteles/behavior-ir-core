import Fraction233.Funs
import FractionContract

open Aeneas Aeneas.Std Result ControlFlow Error

namespace Admission233

private def Cursor (bytes : Slice U8) (stop : Usize) : Prop :=
  stop.val ≤ bytes.val.length ∧ ZeroSuffix bytes.val stop.val

private theorem body_spec (bytes : Slice U8) (stop : Usize) (cursor : Cursor bytes stop) :
    behavior_core.exact.fraction_end_loop.body bytes stop ⦃ r =>
      match r with
      | .done offset => FractionEnd bytes.val offset.val
      | .cont next => Cursor bytes next ∧ next.val < stop.val ⦄ := by
  unfold behavior_core.exact.fraction_end_loop.body
  by_cases positive : stop > 0#usize
  · simp only [ite_eq_left positive]
    have stopPos : 0 < stop.val := by scalar_tac
    have subBound : (1#usize).val ≤ stop.val := by scalar_tac
    apply WP.spec_bind (Usize.sub_spec subBound)
    intro previous hPrevious
    have previousVal : previous.val = stop.val - 1 := by simpa using hPrevious.1
    have stopInside := cursor.1
    have previousInside : previous.val < bytes.val.length := by omega
    apply WP.spec_bind (Slice.index_usize_spec bytes previous previousInside)
    intro byte hByte
    have readPrevious : bytes.val[previous.val]? = some byte := by
      rw [List.getElem?_eq_getElem previousInside, ← hByte]
    by_cases zero : byte = 48#u8
    · simp only [ite_eq_left zero, WP.spec_ok]
      refine ⟨⟨by omega, ?_⟩, by omega⟩
      intro offset above inside
      by_cases same : offset = previous.val
      · rw [same, readPrevious, zero]
      · exact cursor.2 offset (by omega) inside
    · simp only [ite_eq_right zero, WP.spec_ok]
      refine ⟨stopInside, cursor.2, ?_⟩
      intro _
      rw [← previousVal, readPrevious]
      simpa using zero
  · simp only [ite_eq_right positive, WP.spec_ok]
    have stopZero : stop.val = 0 := by scalar_tac
    exact ⟨cursor.1, cursor.2, fun impossible => by omega⟩

theorem loop_spec (bytes : Slice U8) :
    behavior_core.exact.fraction_end_loop bytes (Slice.len bytes)
      ⦃ offset => FractionEnd bytes.val offset.val ⦄ := by
  unfold behavior_core.exact.fraction_end_loop
  have start : (Slice.len bytes).val = bytes.val.length := by scalar_tac
  apply loop.spec_decr_nat (fun (stop : Usize) => stop.val) (Cursor bytes)
  · intro stop cursor
    apply WP.spec_mono (body_spec bytes stop cursor)
    intro result condition
    cases result <;> simpa using condition
  · refine ⟨by omega, ?_⟩
    intro offset above inside
    omega

/-- The generated algorithm can be composed with a known byte-view equality. -/
theorem fraction_end_from_view (text : Str) (view : behavior_core.core.str.Str.as_bytes text = ok text) :
    behavior_core.exact.fraction_end text ⦃ offset => FractionEnd text.val offset.val ⦄ := by
  unfold behavior_core.exact.fraction_end
  rw [view]
  erw [Std.bind_ok]
  exact loop_spec text

theorem extracted_view_exact (text : Str) :
    behavior_core.core.str.Str.as_bytes text = ok text := rfl

theorem fraction_end_with_library (text : Str) :
    behavior_core.exact.fraction_end text ⦃ offset => FractionEnd text.val offset.val ⦄ := by
  exact fraction_end_from_view text (extracted_view_exact text)

#print axioms extracted_view_exact
#print axioms loop_spec
#print axioms fraction_end_from_view
#print axioms fraction_end_with_library

end Admission233
