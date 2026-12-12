import FractionProof

open Aeneas Aeneas.Std Result

namespace Admission233

/-- Restate the complete result type without the helper predicates. -/
theorem checked_tail (text : Str) :
    behavior_core.exact.fraction_end text ⦃ offset =>
      offset.val ≤ text.val.length ∧
      (∀ j, offset.val ≤ j → j < text.val.length → text.val[j]? = some 48#u8) ∧
      (0 < offset.val → text.val[offset.val - 1]? ≠ some 48#u8) ⦄ :=
  fraction_end_with_library text

#print axioms checked_tail
#print axioms FractionEnd.unique
end Admission233
