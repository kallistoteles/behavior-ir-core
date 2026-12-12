import PublicBoolean
import ExactSelectorFlags

namespace Admission245

open Aeneas Aeneas.Std Result
open behavior_core.semantic.types

def exactBooleanResult (operands : List Operand) : Option TypedOutcome :=
  if operands.any isExact then
    some (core.result.Result.Err TypeCode.TypeMismatch)
  else none

private theorem exact_boolean_inner (sig : OpSig) (operands : Slice Operand)
    (logical : sig = .And ∨ sig = .Or) :
    exact_op_inner sig operands ⦃ raw => raw = exactBooleanResult operands.val ⦄ := by
  unfold exact_op_inner
  apply WP.spec_bind (core.slice.SharedSlice.into_iter.spec operands)
  intro cursor initial
  apply WP.spec_bind (generated_flags_fold cursor (false, false, false))
  intro flags folded
  obtain ⟨anyExact, comparison, arithmetic⟩ := flags
  have tracked : anyExact = operands.val.any isExact := by
    have equality := congrArg (fun flags : Flags => flags.1) folded
    rw [fold_flags, initial.1, initial.2] at equality
    simpa using equality
  subst anyExact
  let computed : Result (Option TypedOutcome) :=
    if operands.val.any isExact then
      ok (some (core.result.Result.Err TypeCode.TypeMismatch))
    else ok none
  have byWidth (width : Nat) :
      (match width with
      | 1 => computed
      | 2 => computed
      | _ => computed) = computed := by
    rcases width with _ | _ | _ | width <;> rfl
  rcases logical with rfl | rfl <;>
    change (match (Slice.len operands).val with
      | 1 => computed
      | 2 => computed
      | _ => computed) ⦃ raw => raw = exactBooleanResult operands.val ⦄ <;>
    rw [byWidth] <;> cases h : operands.val.any isExact <;>
    simp only [computed, exactBooleanResult, h, Bool.false_eq_true, ite_false, ite_true, WP.spec_ok]

theorem exact_boolean_cases (sig : OpSig) (operands : Slice Operand)
    (logical : sig = .And ∨ sig = .Or) :
    exact_op sig operands ⦃ raw => raw = exactBooleanResult operands.val ⦄ := by
  unfold exact_op
  apply WP.spec_bind (exact_boolean_inner sig operands logical)
  intro returned result
  subst returned
  cases h : operands.val.any isExact <;>
    simp only [exactBooleanResult, h, Bool.false_eq_true, ite_false, ite_true, WP.spec_ok]

private theorem boolean_operands_exclude_exact (operands : List Operand)
    (boolean : operands.all isBoolean = true) :
    operands.any isExact = false := by
  induction operands with
  | nil => rfl
  | cons head tail ih =>
    simp only [List.all_cons, Bool.and_eq_true] at boolean
    have headOrdinary : isExact head = false := by
      have headBoolean := boolean.1
      cases head <;> simp_all [isBoolean, isExact]
    simp [headOrdinary, ih boolean.2]

theorem public_boolean_complete (sig : OpSig) (operands : Slice Operand)
    (logical : sig = .And ∨ sig = .Or) :
    type_of_op sig operands ⦃ result => expectedBoolean operands.val result ⦄ := by
  unfold type_of_op
  apply WP.spec_bind (exact_boolean_cases sig operands logical)
  intro returned result
  subst returned
  cases h : operands.val.any isExact with
  | true =>
    have refused : ¬ (operands.val.length ≥ 2 ∧ operands.val.all isBoolean = true) := by
      intro accepted
      have noneExact := boolean_operands_exclude_exact operands.val accepted.2
      simp [h] at noneExact
    simp only [exactBooleanResult, h, ite_true, WP.spec_ok, expectedBoolean, ite_eq_right refused]
  | false =>
    have general : type_of_general_op sig operands = type_boolean_list operands := by
      apply named_family_dispatch
      rcases logical with rfl | rfl <;> rfl
    simp only [exactBooleanResult, h, Bool.false_eq_true, ite_false, general]
    exact boolean_list operands

#print axioms exact_boolean_cases
#print axioms public_boolean_complete

end Admission245
