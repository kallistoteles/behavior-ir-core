import FractionProof

open Aeneas Aeneas.Std Result

namespace Admission232

/-- Restate the complete result type without the helper predicates. -/
theorem checked_tail (text : Str) :
    behavior_core.exact.fraction_end text ⦃ offset =>
      offset.val ≤ text.val.length ∧
      (∀ j, offset.val ≤ j → j < text.val.length → text.val[j]? = some 48#u8) ∧
      (0 < offset.val → text.val[offset.val - 1]? ≠ some 48#u8) ⦄ :=
  fraction_end_on_model text

#print axioms checked_tail
#print axioms FractionEnd.unique
end Admission232
