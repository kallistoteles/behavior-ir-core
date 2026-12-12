import ExactArity

namespace Admission237

theorem checked_arity_expected (operands : List α) :
    (match operands.length with
    | 1 => OperandRefs.one <$> operands[0]?
    | 2 => return OperandRefs.two (← operands[0]?) (← operands[1]?)
    | _ => some OperandRefs.other) =
      some (match operands with
      | [a] => OperandRefs.one a
      | [a, b] => OperandRefs.two a b
      | _ => OperandRefs.other) :=
  checked_arity_agrees operands

#print axioms checked_arity_expected

end Admission237
