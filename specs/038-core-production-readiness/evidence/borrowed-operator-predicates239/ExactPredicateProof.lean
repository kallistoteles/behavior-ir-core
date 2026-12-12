import Predicates239.Funs

namespace Admission239

open Aeneas.Std Result
open behavior_core.semantic.types
abbrev Operand := behavior_core.semantic.types.Type

def expectedExact : Operand → Bool
  | .Exact _ => true
  | _ => false

def expectedRatio : Operand → Bool
  | .Exact .Dimensionless => true
  | _ => false

theorem exact_result (value : Operand) :
    is_exact_type value = ok (expectedExact value) := by
  cases value <;> rfl

theorem ratio_result (value : Operand) :
    is_exact_ratio value = ok (expectedRatio value) := by
  cases value with
  | Exact unit => cases unit <;> rfl
  | _ => rfl

theorem ratio_keeps_exact (value : Operand) (ratio : is_exact_ratio value = ok true) :
    is_exact_type value = ok true := by
  rw [ratio_result] at ratio
  rw [exact_result]
  cases value with
  | Exact unit => rfl
  | _ => simp [expectedRatio] at ratio

#print axioms exact_result
#print axioms ratio_result
#print axioms ratio_keeps_exact

end Admission239
