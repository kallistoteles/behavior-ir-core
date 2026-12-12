import ExactWrapperExpected

namespace Admission245

open Aeneas Aeneas.Std Result
open behavior_core.semantic.types

def selectPublicTyping (sig : OpSig) (operands : Slice Operand)
    (exact : Result (Option TypedOutcome)) : Result TypedOutcome := do
  let response ← exact
  match response with
  | none => type_of_general_op sig operands
  | some typed => .ok typed

theorem public_exact_priority (sig : OpSig) (operands : Slice Operand) :
    type_of_op sig operands = selectPublicTyping sig operands (exact_op sig operands) := by
  rfl

theorem public_exact_failure (sig : OpSig) (operands : Slice Operand) (err : Error)
    (failed : exact_op sig operands = fail err) :
    type_of_op sig operands = fail err := by
  unfold type_of_op
  rw [failed]
  erw [Std.bind_fail]

theorem public_exact_divergence (sig : OpSig) (operands : Slice Operand)
    (diverged : exact_op sig operands = .div) :
    type_of_op sig operands = .div := by
  unfold type_of_op
  rw [diverged]
  erw [Std.bind_div]

def selectedFamily (sig : OpSig) :
    Option (Slice Operand → Result TypedOutcome) :=
  match sig with
  | .Cmp .Eq | .Cmp .Ne => some type_equality
  | .Cmp .Lt | .Cmp .Le | .Cmp .Gt | .Cmp .Ge => some type_ordered_comparison
  | .Arith .Add | .Arith .Sub => some type_add_sub
  | .Arith .Mul => some type_multiplication
  | .Arith .Div => some type_division
  | .And | .Or => some type_boolean_list
  | .ValueOr => some type_value_or
  | _ => none

theorem named_family_dispatch (sig : OpSig) (operands : Slice Operand)
    (family : Slice Operand → Result TypedOutcome)
    (identified : selectedFamily sig = some family) :
    type_of_general_op sig operands = family operands := by
  cases sig
  case Cmp comparison => cases comparison <;> cases identified <;> rfl
  case Arith operation => cases operation <;> cases identified <;> rfl
  all_goals cases identified
  all_goals rfl

theorem public_family_dispatch (sig : OpSig) (operands : Slice Operand)
    (family : Slice Operand → Result TypedOutcome)
    (identified : selectedFamily sig = some family)
    (absent : exact_op sig operands = ok none) :
    type_of_op sig operands = family operands := by
  rw [public_exact_priority, absent]
  unfold selectPublicTyping
  erw [Std.bind_ok]
  exact named_family_dispatch sig operands family identified

#print axioms public_exact_priority
#print axioms named_family_dispatch
#print axioms public_family_dispatch

end Admission245
