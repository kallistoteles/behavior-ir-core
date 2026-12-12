import Wrapper243.Funs

namespace Admission243

open Aeneas Aeneas.Std Result
open behavior_core.semantic.types

theorem arity_exact (operands : Slice behavior_core.semantic.types.Type) (expected : Usize) :
    check_arity operands expected =
      ok (if operands.val.length = expected.val then
        core.result.Result.Ok () else core.result.Result.Err TypeCode.TypeMismatch) := by
  unfold check_arity
  by_cases h : operands.val.length = expected.val
  · have widths : operands.len = expected := UScalar.eq_of_val_eq h
    simp [h, widths]
  · have widths : operands.len ≠ expected := fun equal => h (congrArg UScalar.val equal)
    simp [h, widths]

theorem wrapper_failure (sig : OpSig) (operands : Slice behavior_core.semantic.types.Type) (error : Error)
    (inner : exact_op_inner sig operands = fail error) :
    exact_op sig operands = fail error := by
  unfold exact_op
  rw [inner]
  erw [Std.bind_fail]

#print axioms arity_exact
#print axioms wrapper_failure

end Admission243
