import DigitFormatProof

open Aeneas Aeneas.Std Result

namespace Admission235

/-- State the writer result with the raw digit and offset obligations exposed. -/
theorem checked_digit_format (digits : Slice U8) (scale : U32) (negative : Bool)
    (bytes : ∀ i (inside : i < digits.val.length), (digits.val[i]'inside).val < 10)
    (width : scale.val < Usize.max) :
    behavior_core.exact.write_decimal_digits digits scale negative ⦃ output =>
      ∃ (wordScale least : Usize), wordScale.val = scale.val ∧
        ((least.val ≤ wordScale.val ∧ least.val ≤ digits.val.length ∧
          (∀ i, i < least.val → digits.val[i]? = some 0#u8)) ∧
          (least.val < wordScale.val → least.val < digits.val.length →
            digits.val[least.val]? ≠ some 0#u8)) ∧
        output.toList = (if negative then ['-'] else []) ++
          renderTail digits scale.val least.val (max digits.val.length (scale.val + 1)) ⦄ :=
  generated_digit_format digits scale negative bytes width

#print axioms checked_digit_format
end Admission235
