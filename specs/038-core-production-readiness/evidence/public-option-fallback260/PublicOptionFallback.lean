import OptionTyping
import ExactSelectorFlags

namespace Admission260

open Aeneas Aeneas.Std Result
open behavior_core.semantic.types
open Admission245

private def lossy : TypedOutcome := .Err .LossyConversion

private def fallbackExactError (operands : List Admission245.Operand) : Option TypedOutcome :=
  if operands.any isExact then some (.Err .TypeMismatch) else none

def fallbackPreflight (operands : List Admission245.Operand) : Option TypedOutcome :=
  match operands with
  | [_, candidate] => if isExact candidate then some lossy else fallbackExactError operands
  | _ => fallbackExactError operands

def publicFallback (operands : List Admission245.Operand) : Result TypedOutcome :=
  match fallbackPreflight operands with
  | some decided => ok decided
  | none => fallbackGeneral operands

private theorem exact_tag (operand : Admission245.Operand) :
    is_exact_type operand = ok (isExact operand) := by
  cases operand <;> rfl

private theorem uniform_exact_refusal (operands : List Admission245.Operand) :
    (if operands.any isExact then ok (some (core.result.Result.Err TypeCode.TypeMismatch)) else ok none)
      ⦃ raw => raw = fallbackExactError operands ⦄ := by
  cases h : operands.any isExact <;>
    simp only [fallbackExactError, h, Bool.false_eq_true, ite_false, ite_true, WP.spec_ok]

private theorem fallback_exact_inner (operands : Slice Admission245.Operand) :
    exact_op_inner .ValueOr operands ⦃ raw => raw = fallbackPreflight operands.val ⦄ := by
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
  let plain : Result (Option TypedOutcome) :=
    if operands.val.any isExact then ok (some (.Err .TypeMismatch)) else ok none
  let specialized : Result (Option TypedOutcome) := do
    let fallback ← Slice.index_usize operands 1#usize
    let flagged ← is_exact_type fallback
    if flagged then ok (some lossy) else plain
  change (match operands.val.length with
    | 1 => plain
    | 2 => specialized
    | _ => plain) ⦃ raw => raw = fallbackPreflight operands.val ⦄
  have plainResult : plain ⦃ raw => raw = fallbackExactError operands.val ⦄ :=
    uniform_exact_refusal operands.val
  rcases elements : operands.val with _ | ⟨first, tail⟩
  · simpa only [elements, fallbackPreflight, List.length_nil] using plainResult
  · rcases tail with _ | ⟨second, tail⟩
    · simpa only [elements, fallbackPreflight, List.length_cons, List.length_nil] using plainResult
    · cases tail with
      | nil =>
        have index : Slice.index_usize operands 1#usize = ok second := by
          rw [Slice.index_usize, Slice.getElem?_Usize_eq, elements]
          rfl
        change specialized ⦃ raw => raw = fallbackPreflight [first, second] ⦄
        unfold specialized
        rw [index]
        erw [Std.bind_ok]
        rw [exact_tag]
        erw [Std.bind_ok]
        cases second
        case Exact unit => exact (WP.spec_ok (some lossy)).mpr rfl
        all_goals simpa only [elements, fallbackPreflight, isExact, Bool.false_eq_true, ite_false] using plainResult
      | cons third tail =>
        simpa only [elements, fallbackPreflight, List.length_cons] using plainResult

private def noConversion (result : Option TypedOutcome) : Prop :=
  result = none ∨ ∃ error, result = some (core.result.Result.Err error)

private theorem plain_no_conversion (operands : List Admission245.Operand) :
    noConversion (fallbackExactError operands) := by
  unfold fallbackExactError noConversion
  split
  · exact Or.inr ⟨TypeCode.TypeMismatch, rfl⟩
  · exact Or.inl rfl

private theorem fallback_no_conversion (operands : List Admission245.Operand) :
    noConversion (fallbackPreflight operands) := by
  rcases operands with _ | ⟨first, tail⟩
  · exact plain_no_conversion []
  · rcases tail with _ | ⟨second, tail⟩
    · exact plain_no_conversion [first]
    · cases tail with
      | nil =>
        change noConversion (if isExact second then some lossy else fallbackExactError [first, second])
        by_cases present : isExact second = true
        · rw [ite_eq_left present]
          exact Or.inr ⟨TypeCode.LossyConversion, rfl⟩
        · rw [ite_eq_right present]
          exact plain_no_conversion [first, second]
      | cons third tail => exact plain_no_conversion (first :: second :: third :: tail)

private theorem fallback_exact_cases (operands : Slice Admission245.Operand) :
    exact_op .ValueOr operands ⦃ raw => raw = fallbackPreflight operands.val ⦄ := by
  unfold exact_op
  apply WP.spec_bind (fallback_exact_inner operands)
  intro returned result
  subst returned
  rcases fallback_no_conversion operands.val with absent | ⟨error, present⟩
  · rw [absent]
    exact (WP.spec_ok _).mpr rfl
  · rw [present]
    exact (WP.spec_ok _).mpr rfl

private theorem observed_result {R : Type} (actual : Result R) (expected : R)
    (observed : actual ⦃ output => output = expected ⦄) :
    actual = ok expected := by
  cases actual with
  | ret output => exact congrArg ok ((WP.spec_ok output).mp observed)
  | vis effect next => exact ((WP.spec_vis effect next).mp observed).elim
  | div => exact (WP.spec_div.mp observed).elim

theorem exact_public_option_fallback (operands : Slice Admission245.Operand) :
    type_of_op .ValueOr operands = publicFallback operands.val := by
  have observed : exact_op .ValueOr operands = ok (fallbackPreflight operands.val) :=
    observed_result _ _ (fallback_exact_cases operands)
  unfold type_of_op
  rw [observed]
  erw [Std.bind_ok]
  cases selected : fallbackPreflight operands.val with
  | none =>
    simpa [type_of_general_op, publicFallback, selected] using exact_fallback_general operands
  | some decided =>
    simp [publicFallback, selected]

#print axioms exact_public_option_fallback

end Admission260
