namespace Admission237

inductive OperandRefs (α : Type) where
  | one (operand : α)
  | two (first second : α)
  | other

def matchOriginal (operands : List α) : OperandRefs α :=
  match operands with
  | [operand] => .one operand
  | [first, second] => .two first second
  | _ => .other

def classifyChecked (operands : List α) : Option (OperandRefs α) :=
  match operands.length with
  | 1 => .one <$> operands[0]?
  | 2 => return .two (← operands[0]?) (← operands[1]?)
  | _ => some .other

theorem checked_arity_agrees (operands : List α) :
    classifyChecked operands = some (matchOriginal operands) := by
  cases operands with
  | nil => rfl
  | cons first tail =>
    cases tail with
    | nil => rfl
    | cons second tail =>
      cases tail with
      | nil => rfl
      | cons third rest => rfl

#print axioms checked_arity_agrees

end Admission237
