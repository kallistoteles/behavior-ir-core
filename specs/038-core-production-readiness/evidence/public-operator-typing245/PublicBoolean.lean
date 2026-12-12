import PublicOperatorContract

namespace Admission245

open Aeneas Aeneas.Std Result ControlFlow
open behavior_core.semantic.types

def isBoolean : Operand → Bool
  | .BooleanType => true
  | _ => false

theorem boolean_tag (operand : Operand) :
    is_boolean_operand operand = ok (isBoolean operand) := by
  cases operand <;> rfl

theorem boolean_scan (operands : Slice Operand) (allowed : Bool) (start : Usize) :
    type_boolean_list_loop operands allowed start
      ⦃ found => found = (allowed && (operands.val.drop start.val).all isBoolean) ⦄ := by
  unfold type_boolean_list_loop
  let expected := allowed && (operands.val.drop start.val).all isBoolean
  let invariant (state : Bool × Usize) :=
    (state.1 && (operands.val.drop state.2.val).all isBoolean) = expected
  apply loop.spec_decr_nat (fun (state : Bool × Usize) => operands.val.length - state.2.val) invariant
  · intro state hState
    obtain ⟨prior, index⟩ := state
    cases prior with
    | false =>
      simp only [type_boolean_list_loop.body, Bool.false_eq_true, ite_false, WP.spec_ok]
      exact hState
    | true =>
      by_cases inside : index < operands.len
      · have atOperand : index.val < operands.val.length := by scalar_tac
        have fits : index.val + (1#usize).val ≤ Usize.max := by scalar_tac
        simp only [type_boolean_list_loop.body, ite_true, ite_eq_left inside]
        apply WP.spec_bind (Slice.index_usize_spec operands index atOperand)
        intro operand hOperand
        rw [boolean_tag]
        erw [Std.bind_ok]
        apply WP.spec_bind (Usize.add_spec fits)
        intro next hNext
        simp only [WP.spec_ok]
        have nextValue : next.val = index.val + 1 := by simpa using hNext
        constructor
        · change (isBoolean operand && (operands.val.drop next.val).all isBoolean) = expected
          have previous : (operands.val.drop index.val).all isBoolean = expected := by
            simpa [invariant] using hState
          rw [List.drop_eq_getElem_cons atOperand, List.all_cons, ← hOperand] at previous
          simpa [nextValue] using previous
        · omega
      · have past : operands.val.length ≤ index.val := by scalar_tac
        simp only [type_boolean_list_loop.body, ite_true, ite_eq_right inside, WP.spec_ok]
        have previous : (operands.val.drop index.val).all isBoolean = expected := by
          simpa [invariant] using hState
        rw [List.drop_eq_nil_of_le past] at previous
        exact previous
  · rfl

def expectedBoolean (operands : List Operand) (outcome : TypedOutcome) : Prop :=
  if operands.length ≥ 2 ∧ operands.all isBoolean = true then
    ∃ conversions : Conversions,
      outcome = core.result.Result.Ok (.BooleanType, conversions) ∧
        conversions.val = List.replicate operands.length Conv.Keep
  else outcome = core.result.Result.Err TypeCode.TypeMismatch

theorem boolean_list (operands : Slice Operand) :
    type_boolean_list operands ⦃ outcome => expectedBoolean operands.val outcome ⦄ := by
  unfold type_boolean_list
  apply WP.spec_bind (boolean_scan operands (decide (operands.len ≥ 2#usize)) 0#usize)
  intro passed hPassed
  have enough : operands.len ≥ 2#usize ↔ operands.val.length ≥ 2 := by scalar_tac
  have hPassed : passed = (decide (operands.val.length ≥ 2) && operands.val.all isBoolean) := by
    simpa [enough] using hPassed
  by_cases accepted : operands.val.length ≥ 2 ∧ operands.val.all isBoolean = true
  · have yes : passed = true := by simp [hPassed, accepted.1, accepted.2]
    simp only [yes, ite_true]
    apply WP.spec_bind (alloc.vec.from_elem_spec _ Conv.Keep operands.len (by rfl))
    intro conversions built
    simp only [WP.spec_ok, expectedBoolean, ite_eq_left accepted]
    exact ⟨conversions, rfl, built.1⟩
  · have no : passed = false := by
      by_cases width : operands.val.length ≥ 2
      · cases same : operands.val.all isBoolean with
        | false => simp [hPassed, same]
        | true => exact (accepted ⟨width, same⟩).elim
      · simp [hPassed, width]
    simp only [no, Bool.false_eq_true, ite_false, WP.spec_ok, expectedBoolean, ite_eq_right accepted]

theorem public_boolean_list (sig : OpSig) (operands : Slice Operand)
    (boolean : sig = .And ∨ sig = .Or)
    (absent : exact_op sig operands = ok none) :
    type_of_op sig operands ⦃ outcome => expectedBoolean operands.val outcome ⦄ := by
  have chosen : selectedFamily sig = some type_boolean_list := by
    rcases boolean with rfl | rfl <;> rfl
  rw [public_family_dispatch sig operands type_boolean_list chosen absent]
  exact boolean_list operands

#print axioms boolean_list
#print axioms public_boolean_list

end Admission245
