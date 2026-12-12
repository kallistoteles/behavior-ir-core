import FractionProof
import NativeStd105

open Aeneas Aeneas.Std Result

namespace Admission233

private theorem offset_has_boundary (text : Str) (offset : Usize)
    (tail : FractionEnd text.val offset.val) : AsciiHelpers101.boundary text offset.val = true := by
  unfold AsciiHelpers101.boundary
  by_cases endpoint : offset.val = 0 ∨ offset.val = text.val.length
  · simp [endpoint]
  · have within := tail.1
    have unequal : offset.val ≠ text.val.length := fun eq => endpoint (Or.inr eq)
    have inside : offset.val < text.val.length := by omega
    have zero := tail.2.1 offset.val (Nat.le_refl _) inside
    simp [endpoint, zero]

/-- Compose the verified scan with the existing translated Rust boundary check. -/
theorem fraction_end_boundary_exact (text : Str) :
    (do
      let offset ← behavior_core.exact.fraction_end text
      native104probe.boundary text offset) = ok true := by
  apply AsciiHelpers101.eq_ok_of_spec
  apply WP.spec_bind (fraction_end_with_library text)
  intro offset tail
  rw [NativeStd105.boundary_exact]
  rw [offset_has_boundary text offset tail]
  exact (WP.spec_ok true).mpr rfl

#print axioms fraction_end_boundary_exact
end Admission233
