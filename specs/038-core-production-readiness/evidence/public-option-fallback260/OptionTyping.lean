import ExactWrapperExpected
import RecursiveOperandContract

namespace Admission260

open Aeneas Aeneas.Std Result
open behavior_core.semantic.types
open Admission245

def coercion (expected actual : Admission245.Operand) : Result (Option Conv) := do
  let same ← Admission246.compareOperand expected actual
  if same then ok (some .Keep)
  else
    match expected, actual with
    | .Decimal, .Int => ok (some .ToDecimal)
    | .Option payload, candidate => do
      let samePayload ← Admission246.compareOperand payload candidate
      ok (if samePayload then some .Some else none)
    | _, _ => ok none

theorem exact_coercion (expected actual : Admission245.Operand) :
    coerce expected actual = coercion expected actual := by
  unfold coerce coercion
  rw [Admission246.equality_matches_structure]
  congr 1
  funext same
  cases same
  · cases expected
    case Decimal => cases actual <;> rfl
    case Option inner =>
      simp only [Bool.false_eq_true, ite_false]
      rw [Admission246.equality_matches_structure]
      congr 1
      funext equal
      cases equal <;> rfl
    all_goals rfl
  · rfl

private def mismatch : TypedOutcome := .Err .TypeMismatch

private def toConversionVec (coercion : Conv) : Conversions :=
  alloc.slice.Slice.into_vec (Std.Array.to_slice
    (Array.make 2#usize [.Keep, coercion] : Array Conv 2#usize))

theorem conversion_vec (second : Conv) : (toConversionVec second).val = [.Keep, second] := rfl

def fallbackPair : Admission245.Operand → Admission245.Operand → Result TypedOutcome
  | .Option payload, fallback => do
    let choice ← coercion payload fallback
    match choice with
    | some .Keep => ok (.Ok (payload, toConversionVec .Keep))
    | some .ToDecimal => ok (.Ok (payload, toConversionVec .ToDecimal))
    | _ => ok mismatch
  | _, _ => ok mismatch

def fallbackGeneral : List Admission245.Operand → Result TypedOutcome
  | [left, right] => fallbackPair left right
  | _ => ok mismatch

private theorem exact_fallback_pair (operands : Slice Admission245.Operand) (left right : Admission245.Operand)
    (contents : operands.val = [left, right]) :
    type_value_or operands = fallbackPair left right := by
  have two : operands.val.length = (2#usize).val := by rw [contents]; rfl
  have first : Slice.index_usize operands 0#usize = ok left := by
    rw [Slice.index_usize, Slice.getElem?_Usize_eq, contents]
    rfl
  have second : Slice.index_usize operands 1#usize = ok right := by
    rw [Slice.index_usize, Slice.getElem?_Usize_eq, contents]
    rfl
  unfold type_value_or
  rw [arity_exact, ite_eq_left two]
  erw [Std.bind_ok]
  simp only [core.result.Result.Insts.CoreOpsTry.branch]
  erw [Std.bind_ok]
  rw [first]
  erw [Std.bind_ok]
  rw [second]
  erw [Std.bind_ok]
  cases left
  case Option payload =>
    dsimp only [fallbackPair]
    rw [exact_coercion]
    congr 1
    funext choice
    cases choice with
    | none => rfl
    | some conversion =>
      cases conversion <;>
        simp [Admission246.clone_same_value, Std.lift, toConversionVec, mismatch]
  all_goals rfl

private theorem fallback_wrong_width (operands : Slice Admission245.Operand)
    (width : operands.val.length ≠ 2) :
    type_value_or operands = ok mismatch := by
  have different : operands.val.length ≠ (2#usize).val := width
  unfold type_value_or
  rw [arity_exact, ite_eq_right different]
  erw [Std.bind_ok]
  simp only [core.result.Result.Insts.CoreOpsTry.branch]
  erw [Std.bind_ok]
  simp [core.result.Result.Insts.CoreOpsTry_traitFromResidualResult.from_residual, mismatch]

theorem exact_fallback_general (operands : Slice Admission245.Operand) :
    type_value_or operands = fallbackGeneral operands.val := by
  rcases elements : operands.val with _ | ⟨first, rest⟩
  · rw [fallback_wrong_width operands (by simp [elements])]
    rfl
  · rcases rest with _ | ⟨second, rest⟩
    · rw [fallback_wrong_width operands (by simp [elements])]
      rfl
    · cases rest with
      | nil => exact exact_fallback_pair operands first second elements
      | cons third tail =>
        rw [fallback_wrong_width operands (by simp [elements])]
        rfl

#print axioms exact_coercion
#print axioms exact_fallback_general

end Admission260
