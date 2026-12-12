import PublicBooleanComplete

namespace Admission249

open Aeneas Aeneas.Std Result
open behavior_core.semantic.types
open Admission245

inductive UnaryPredicate where
  | negation
  | isNone
  | isSome
  | membership : Usize → UnaryPredicate

def UnaryPredicate.signature : UnaryPredicate → OpSig
  | .negation => .Not
  | .isNone => .IsNone
  | .isSome => .IsSome
  | .membership count => .In count

private def keep : Conversions :=
  alloc.slice.Slice.into_vec (Std.Array.to_slice
    (Array.make 1#usize [Conv.Keep] : Array Conv 1#usize))

theorem keep_contents : keep.val = [Conv.Keep] := rfl

private def boolResult : TypedOutcome := .Ok (.BooleanType, keep)
private def mismatch : TypedOutcome := .Err .TypeMismatch

private def unaryOperand : UnaryPredicate → Operand → TypedOutcome
  | .negation, .BooleanType => boolResult
  | .isNone, .Option _ | .isSome, .Option _ => boolResult
  | .membership count, operand =>
    if count = 0#usize then .Err .EmptyIn
    else match operand with
      | .Option _ | .Entity _ => mismatch
      | _ => boolResult
  | _, _ => mismatch

def unaryGeneral (mode : UnaryPredicate) : List Operand → TypedOutcome
  | [operand] => unaryOperand mode operand
  | _ => mismatch

def unaryPublic (mode : UnaryPredicate) (operands : List Operand) : TypedOutcome :=
  if operands.any isExact then mismatch else unaryGeneral mode operands

private theorem unary_general_singleton (mode : UnaryPredicate) (operands : Slice Operand)
    (operand : Operand) (contents : operands.val = [operand]) :
    type_of_general_op mode.signature operands = ok (unaryGeneral mode [operand]) := by
  have one : operands.val.length = (1#usize).val := by rw [contents]; rfl
  have first : Slice.index_usize operands 0#usize = ok operand := by
    rw [Slice.index_usize, Slice.getElem?_Usize_eq, contents]
    rfl
  cases mode <;> unfold UnaryPredicate.signature type_of_general_op <;>
    rw [arity_exact, ite_eq_left one] <;> erw [Std.bind_ok] <;>
    simp only [core.result.Result.Insts.CoreOpsTry.branch] <;> erw [Std.bind_ok] <;>
    rw [first] <;> erw [Std.bind_ok] <;>
    cases operand <;> simp [unaryGeneral, unaryOperand, mismatch, boolResult, keep, Std.lift]
  all_goals split <;> simp_all

private theorem unary_general_wrong_width (mode : UnaryPredicate) (operands : Slice Operand)
    (width : operands.val.length ≠ 1) :
    type_of_general_op mode.signature operands = ok mismatch := by
  have notOne : operands.val.length ≠ (1#usize).val := width
  cases mode <;> unfold UnaryPredicate.signature type_of_general_op <;>
    rw [arity_exact, ite_eq_right notOne] <;> erw [Std.bind_ok] <;>
    simp only [core.result.Result.Insts.CoreOpsTry.branch] <;>
    erw [Std.bind_ok] <;>
    simp [core.result.Result.Insts.CoreOpsTry_traitFromResidualResult.from_residual,
      mismatch]

theorem unary_general_typing (mode : UnaryPredicate) (operands : Slice Operand) :
    type_of_general_op mode.signature operands = ok (unaryGeneral mode operands.val) := by
  rcases elements : operands.val with _ | ⟨operand, rest⟩
  · rw [unary_general_wrong_width mode operands (by simp [elements])]
    rfl
  · cases rest with
    | nil => exact unary_general_singleton mode operands operand elements
    | cons next tail =>
      rw [unary_general_wrong_width mode operands (by simp [elements])]
      rfl

private theorem unary_inner_exact (mode : UnaryPredicate) (operands : Slice Operand) :
    exact_op_inner mode.signature operands ⦃ raw => raw = exactBooleanResult operands.val ⦄ := by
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
    if operands.val.any isExact then ok (some mismatch) else ok none
  have byWidth (width : Nat) :
      (match width with
      | 1 => computed
      | 2 => computed
      | _ => computed) = computed := by
    rcases width with _ | _ | _ | width <;> rfl
  cases mode <;>
    change (match (Slice.len operands).val with
      | 1 => computed
      | 2 => computed
      | _ => computed) ⦃ raw => raw = exactBooleanResult operands.val ⦄ <;>
    rw [byWidth] <;> cases h : operands.val.any isExact <;>
    simp only [computed, mismatch, exactBooleanResult, h, Bool.false_eq_true, ite_false, ite_true, WP.spec_ok]

private theorem unary_exact_cases (mode : UnaryPredicate) (operands : Slice Operand) :
    exact_op mode.signature operands ⦃ raw => raw = exactBooleanResult operands.val ⦄ := by
  unfold exact_op
  apply WP.spec_bind (unary_inner_exact mode operands)
  intro returned result
  subst returned
  cases h : operands.val.any isExact <;>
    simp only [exactBooleanResult, h, Bool.false_eq_true, ite_false, ite_true, WP.spec_ok]

theorem public_unary_typing (mode : UnaryPredicate) (operands : Slice Operand) :
    type_of_op mode.signature operands ⦃ result => result = unaryPublic mode operands.val ⦄ := by
  unfold type_of_op
  apply WP.spec_bind (unary_exact_cases mode operands)
  intro returned result
  subst returned
  cases h : operands.val.any isExact with
  | true => simp only [exactBooleanResult, h, ite_true, WP.spec_ok, unaryPublic, mismatch]
  | false =>
    simp only [exactBooleanResult, h, Bool.false_eq_true, ite_false, unaryPublic, unary_general_typing, WP.spec_ok]

#print axioms keep_contents
#print axioms unary_general_typing
#print axioms public_unary_typing

end Admission249
