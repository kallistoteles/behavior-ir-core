module
public import BehaviorCore.Funs
public import AsciiHelpers101Support
@[expose] public section
open Aeneas Aeneas.Std Result Error

namespace NativeStd105

/-- Exact data result of the actual generated standard-library body. -/
theorem as_bytes_exact (s : Str) :
    native104probe.core.str.Str.as_bytes s = ok s := by
  rfl

theorem byte_view_exact (s : Str) :
    native104probe.byte_view s = ok s := by
  rfl

/-- Conditional on the explicit, existing concrete first-read model.
    Native source correspondence for that external function remains open. -/
theorem first_model_exact (s : Str) :
    native104probe.first s = ok s.val.head? := by
  simp only [native104probe.first, native104probe.core.str.Str.as_bytes,
    core.slice.Slice.first, id]
  erw [Std.bind_ok]

/-- Complete result equality includes absence of failure and divergence.
    The independent byte-boundary predicate predates this extraction. -/
theorem boundary_exact (s : Str) (i : Usize) :
    native104probe.boundary s i = ok (AsciiHelpers101.boundary s i.val) := by
  cases hi : i.val with
  | zero =>
    simp [native104probe.boundary, native104probe.core.str.Str.is_char_boundary,
      hi, AsciiHelpers101.boundary]
  | succ n =>
    have ht : ((i >= Slice.len s) || (i < Slice.len s)) = true := by scalar_tac
    have hz : i.val ≠ 0 := by omega
    simp only [native104probe.boundary, native104probe.core.str.Str.is_char_boundary, hi, id]
    have ha : massert (((i >= Slice.len s) || (i < Slice.len s)) = true) = ok () :=
      (massert_ok _).mpr ht
    rw [ha]
    erw [Std.bind_ok]
    by_cases hge : i >= Slice.len s
    . simp only [if_pos hge]
      have hlen : s.val.length ≤ i.val := by scalar_tac
      by_cases he : i.val = s.val.length
      . have heq : i = Slice.len s := by scalar_tac
        have he' : n + 1 = s.val.length := by omega
        simp [heq, AsciiHelpers101.boundary, he']
      . have hne : i ≠ Slice.len s := by scalar_tac
        have hn : s.val[i.val]? = none := by simp; omega
        simp [AsciiHelpers101.boundary, ← hi, hz, he, hn, hne]
    . simp only [if_neg hge]
      have hbound : i.val < s.val.length := by scalar_tac
      have he : i.val ≠ s.val.length := by omega
      have hget : Slice.index_usize s i = ok s.val[i.val] :=
        AsciiHelpers101.eq_ok_of_spec _ _ (Slice.index_usize_spec s i hbound)
      rw [hget]
      erw [Std.bind_ok]
      simp only [lift]
      erw [Std.bind_ok]
      have hc (b : U8) :
          decide (UScalar.hcast .I8 b >= (-64)#i8) =
          decide (b.val < 128 ∨ 192 ≤ b.val) := by
        congr 1
        simp only [ge_iff_le, IScalar.le_equiv, UScalar.hcast_val_eq]
        have hb := b.hBounds
        norm_num [IScalarTy.numBits, Int.bmod] at *
        split <;> omega
      rw [hc]
      simp [AsciiHelpers101.boundary, ← hi, hz, he, List.getElem?_eq_getElem hbound]


end NativeStd105
