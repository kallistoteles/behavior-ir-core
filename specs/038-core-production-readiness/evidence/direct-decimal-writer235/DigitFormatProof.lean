import DigitTrimProof
import DigitWriteProof

open Aeneas Aeneas.Std Result

namespace Admission235

/-- Connect both actual generated loops within the whole digit writer. -/
theorem generated_digit_format (digits : Slice U8) (scale : U32) (negative : Bool)
    (valid : DecimalDigits digits) (width : scale.val < Usize.max) :
    behavior_core.exact.write_decimal_digits digits scale negative ⦃ text =>
      ∃ (wordScale least : Usize), wordScale.val = scale.val ∧
        TrimResult digits wordScale least ∧
        text.toList = (if negative then ['-'] else []) ++
          renderTail digits scale.val least.val (max digits.val.length (scale.val + 1)) ⦄ := by
  unfold behavior_core.exact.write_decimal_digits
  have castBound : scale.val ≤ UScalar.max .Usize := by scalar_tac
  apply WP.spec_bind (UScalar.cast_inBounds_spec .Usize scale castBound)
  intro wordScale sameScale
  apply WP.spec_bind (generated_trim digits wordScale)
  intro least trimmed
  have incrementBound : wordScale.val + (1#usize).val ≤ Usize.max := by scalar_tac
  apply WP.spec_bind (Usize.add_spec incrementBound)
  intro padded paddedValue
  simp only [lift, Std.bind_ok, alloc.string.String.new]
  have sign : (if negative then alloc.string.String.push "" '-' else ok "") =
      ok (if negative then "-" else "") := by cases negative <;> rfl
  rw [sign]
  erw [Std.bind_ok]
  apply WP.spec_mono (generated_writer digits wordScale least _ _ valid)
  intro text output
  refine ⟨wordScale, least, sameScale, trimmed, ?_⟩
  have widthValue :
      (core.cmp.impls.OrdUsize.max (Slice.len digits) padded).val =
        max digits.val.length (scale.val + 1) := by scalar_tac
  rw [output, widthValue, sameScale]
  cases negative <;> rfl

#print axioms generated_digit_format
end Admission235
