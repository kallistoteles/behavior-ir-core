import ExactPredicateProof

namespace Admission239

open Aeneas.Std Result
open behavior_core.semantic.types

theorem predicates_agree (value : Operand) :
    is_exact_type value = ok (match value with | .Exact _ => true | _ => false) ∧
    is_exact_ratio value = ok (match value with | .Exact .Dimensionless => true | _ => false) :=
  ⟨exact_result value, ratio_result value⟩

#print axioms predicates_agree

end Admission239
