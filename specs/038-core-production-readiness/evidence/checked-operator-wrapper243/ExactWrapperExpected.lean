import ExactWrapperArity
import ExactWrapperContract

namespace Admission243

open Aeneas Aeneas.Std Result
open behavior_core.semantic.types

theorem observed_wrapper (sig : OpSig) (operands : Slice Operand) :
    (∀ raw, exact_op_inner sig operands = ok raw →
      exact_op sig operands ⦃ result => expectedWrapper sig operands.val raw result ⦄) ∧
    (∀ error, exact_op_inner sig operands = fail error → exact_op sig operands = fail error) ∧
    (exact_op_inner sig operands = .div → exact_op sig operands = .div) := by
  refine ⟨generated_wrapper sig operands, wrapper_failure sig operands, ?_⟩
  intro inner
  unfold exact_op
  rw [inner]
  erw [Std.bind_div]

#print axioms observed_wrapper

end Admission243
