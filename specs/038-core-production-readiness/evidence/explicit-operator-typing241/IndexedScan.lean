namespace Admission241

def cursorAny (test : α → Bool) (operands : List α) (index : Nat) : Bool :=
  if within : index < operands.length then
    if test operands[index] then true
    else cursorAny test operands (index + 1)
  else
    false
termination_by operands.length - index
decreasing_by omega

theorem cursor_any (test : α → Bool) (operands : List α) (index : Nat) :
    cursorAny test operands index = (operands.drop index).any test := by
  rw [cursorAny]
  split
  next within =>
    rw [List.drop_eq_getElem_cons within, List.any_cons]
    cases hit : test operands[index] with
    | true => rfl
    | false => exact cursor_any test operands (index + 1)
  next outside =>
    rw [List.drop_eq_nil_of_le (Nat.le_of_not_gt outside)]
    rfl

termination_by operands.length - index
decreasing_by omega

private theorem all_matches (test : α → Bool) (operands : List α) :
    Bool.not (operands.any (fun operand => Bool.not (test operand))) = operands.all test := by
  induction operands with
  | nil => rfl
  | cons first tail ih => simp [ih, Bool.not_or]

theorem cursor_all (test : α → Bool) (operands : List α) (index : Nat) :
    Bool.not (cursorAny (fun operand => Bool.not (test operand)) operands index) = (operands.drop index).all test := by
  rw [cursor_any]
  exact all_matches test _

#print axioms cursor_any
#print axioms cursor_all

end Admission241
