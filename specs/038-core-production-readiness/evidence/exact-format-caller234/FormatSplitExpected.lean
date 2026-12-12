import FormatSplitProof

open Aeneas Aeneas.Std Result

namespace Admission234

theorem checked_trim_value (text : Str) :
    behavior_core.exact.fraction_end text ⦃ offset =>
      digitsValue text.val * 10 ^ offset.val =
        digitsValue (text.val.take offset.val) * 10 ^ text.val.length ⦄ :=
  generated_preserves_value text

theorem checked_padded_split (text : Str) (scale : Usize)
    (bytes : ∀ j, j < text.val.length → ∃ byte : U8,
      text.val[j]? = some byte ∧ 48 ≤ byte.val ∧ byte.val ≤ 57)
    (width : scale.val < text.val.length) :
    (do
      let cut ← Slice.len text - scale
      native104probe.boundary text cut) = ok true :=
  first_split_at_scale text scale bytes width

#print axioms checked_trim_value
#print axioms checked_padded_split
#print axioms Admission233.fraction_end_boundary_exact
end Admission234
