import Core038.TypingOperands
import Core038.UnaryDispatch

set_option warningAsError true
set_option autoImplicit false
set_option linter.unusedSimpArgs false
open Aeneas Aeneas.Std
open behavior_core.semantic.types
open Core038.TypingRepresentation Core038.TypingOperands

namespace Core038.TypingDispatch

abbrev NativeType := behavior_core.semantic.types.Type

def scanBody (predicate : NativeType → Bool) (fallback : Bool)
    (values : Slice NativeType) (index : Usize) : Result (ControlFlow Usize Bool) :=
  match values.val[index.val]? with
  | none => Result.ok (.done fallback)
  | some value =>
    if predicate value then Result.ok (.done true)
    else do
      let next ← index + 1#usize
      Result.ok (.cont next)

theorem successor_exact (values : Slice NativeType) (index : Usize)
    (within : index.val < values.val.length) :
    ∃ next, index + 1#usize = Result.ok next ∧ next.val = index.val + 1 := by
  have lengthBound := values.length_ineq
  have bound : index.val + 1 ≤ Usize.max := by omega
  have strictBound : index.val + 1 < 2^UScalarTy.Usize.numBits := by scalar_tac
  have platformBound : index.val + 1 < 2^System.Platform.numBits := strictBound
  let next := Usize.ofNatCore (index.val + 1) strictBound
  refine ⟨next, ?_, by simp [next]⟩
  change UScalar.add index (1#usize) = Result.ok next
  simp [UScalar.add, UScalar.tryMk, UScalar.tryMkOpt, next, platformBound]
  rfl

theorem scan_exact (predicate : NativeType → Bool) (fallback : Bool)
    (values : Slice NativeType) (index : Usize) (within : index.val ≤ values.val.length) :
    loop (scanBody predicate fallback values) index =
      Result.ok ((values.val.drop index.val).any predicate || fallback) := by
  generalize remainingEq : values.val.length - index.val = remaining
  induction remaining using Nat.strong_induction_on generalizing index with
  | h remaining ih =>
    rw [loop]
    by_cases entryExists : index.val < values.val.length
    · have entry := List.getElem?_eq_getElem entryExists
      have splitList := List.drop_eq_getElem_cons entryExists
      by_cases accepted : predicate values.val[index.val] = true
      · simp only [scanBody, entry, accepted, splitList, List.any_cons, Bool.true_or, ite_true, bind_ok]
      · obtain ⟨next, addition, nextValue⟩ := successor_exact values index entryExists
        have nextWithin : next.val ≤ values.val.length := by omega
        have decreased : values.val.length - next.val < remaining := by omega
        have recurse := ih (values.val.length - next.val) decreased next nextWithin rfl
        simp only [scanBody, entry, accepted, addition, splitList, List.any_cons, Bool.false_or, Bool.or_false, Bool.or_true, Bool.false_eq_true, ite_false, bind_ok]
        rw [recurse]
        simp only [nextValue]
    · have outside : values.val.length ≤ index.val := by omega
      simp only [scanBody, List.getElem?_eq_none_iff.mpr outside, List.drop_eq_nil_of_le outside, List.any_nil, Bool.false_or, bind_ok]


def exactPredicate : NativeType → Bool
  | .Exact _ => true
  | _ => false

def arithmeticPredicate : NativeType → Bool
  | .Decimal | .Exact _ => true
  | .Nominal info => decide (info.value.underlying = .Decimal)
  | _ => false

def fixedPredicate : NativeType → Bool
  | .Nominal info => decide (info.value.underlying = .Decimal) && info.value.scale.isSome
  | .Exact (.Nominal info) => info.value.scale.isSome
  | _ => false

def contextPredicate : NativeType → Bool
  | .Nominal info | .Exact (.Nominal info) => info.value.scale.isSome
  | _ => false

theorem arithmetic_predicate_exact (value : NativeType) :
    arithmetic_engaged value = Result.ok (arithmeticPredicate value) := by
  cases value <;> simp [arithmetic_engaged, arithmeticPredicate,
    alloc.sync.Arc.Insts.CoreOpsDerefDeref.deref, Core038.TypingIdentity.prim_eq_exact]

theorem fixed_predicate_exact (value : NativeType) :
    comparison_fixed value = Result.ok (fixedPredicate value) := by
  cases value <;> simp [comparison_fixed, fixedPredicate,
    alloc.sync.Arc.Insts.CoreOpsDerefDeref.deref, Core038.TypingIdentity.prim_eq_exact,
    core.option.Option.is_some]
  · split <;> simp_all
  · rename_i unit
    cases unit <;> simp [alloc.sync.Arc.Insts.CoreOpsDerefDeref.deref, core.option.Option.is_some]

theorem exact_body_exact (values : Slice NativeType) (index : Usize) :
    exact_op_inner_loop0.body values index = scanBody exactPredicate false values index := by
  simp only [exact_op_inner_loop0.body, slice_get_exact]
  cases entry : values.val[index.val]? with
  | none => simp [scanBody, entry]
  | some value => cases value <;> simp [scanBody, entry, exactPredicate]

theorem arithmetic_body_exact (values : Slice NativeType) (index : Usize) :
    exact_op_inner_loop1.body values index = scanBody arithmeticPredicate false values index := by
  simp only [exact_op_inner_loop1.body, slice_get_exact, arithmetic_predicate_exact]
  cases entry : values.val[index.val]? <;> simp [scanBody, entry]

theorem arithmetic_body3_exact (values : Slice NativeType) (index : Usize) :
    exact_op_inner_loop3.body values index = scanBody arithmeticPredicate false values index := by
  simp only [exact_op_inner_loop3.body, slice_get_exact, arithmetic_predicate_exact]
  cases entry : values.val[index.val]? <;> simp [scanBody, entry]

theorem fixed_body_exact (values : Slice NativeType) (index : Usize) (fallback : Bool) :
    exact_op_inner_loop2.body values fallback index = scanBody fixedPredicate fallback values index := by
  simp only [exact_op_inner_loop2.body, slice_get_exact, fixed_predicate_exact]
  cases entry : values.val[index.val]? <;> simp [scanBody, entry]

theorem context_body_exact (values : Slice NativeType) (index : Usize) :
    exact_op_loop0.body values index = scanBody contextPredicate false values index := by
  simp only [exact_op_loop0.body, slice_get_exact]
  cases entry : values.val[index.val]? with
  | none => simp [scanBody, entry]
  | some value =>
    cases value <;> simp [scanBody, entry, fixed_scale, contextPredicate,
      alloc.sync.Arc.Insts.CoreOpsDerefDeref.deref, core.option.Option.is_some]
    · rename_i info
      by_cases scale : info.value.scale.isSome = true <;> simp [scale]
    · rename_i unit
      cases unit <;> simp [fixed_scale, alloc.sync.Arc.Insts.CoreOpsDerefDeref.deref,
        core.option.Option.is_some]
      rfl

theorem exact_scan (values : Slice NativeType) :
    exact_op_inner_loop0 0#usize values = Result.ok (values.val.any exactPredicate) := by
  simp only [exact_op_inner_loop0, exact_body_exact]
  simpa using scan_exact exactPredicate false values 0#usize (by simp)

theorem arithmetic_scan (values : Slice NativeType) :
    exact_op_inner_loop1 0#usize values = Result.ok (values.val.any arithmeticPredicate) := by
  simp only [exact_op_inner_loop1, arithmetic_body_exact]
  simpa using scan_exact arithmeticPredicate false values 0#usize (by simp)

theorem arithmetic_scan3 (values : Slice NativeType) :
    exact_op_inner_loop3 0#usize values = Result.ok (values.val.any arithmeticPredicate) := by
  simp only [exact_op_inner_loop3, arithmetic_body3_exact]
  simpa using scan_exact arithmeticPredicate false values 0#usize (by simp)

theorem fixed_scan (values : Slice NativeType) (fallback : Bool) :
    exact_op_inner_loop2 0#usize values fallback =
      Result.ok (values.val.any fixedPredicate || fallback) := by
  simp only [exact_op_inner_loop2, fixed_body_exact]
  simpa using scan_exact fixedPredicate fallback values 0#usize (by simp)

theorem context_scan (values : Slice NativeType) :
    exact_op_loop0 0#usize values = Result.ok (values.val.any contextPredicate) := by
  simp only [exact_op_loop0, context_body_exact]
  simpa using scan_exact contextPredicate false values 0#usize (by simp)

def negativePre (values : List NativeType) : Option NativeOutcome :=
  if values.any exactPredicate then some (.Err .TypeMismatch) else none

def presentPre (values : List NativeType) : Option NativeOutcome :=
  match values with
  | [.Exact _] => some (.Err .LossyConversion)
  | _ => negativePre values

theorem inner_not_exact (values : Slice NativeType) :
    exact_op_inner .Not values = Result.ok (negativePre values.val) := by
  simp only [exact_op_inner, exact_scan, arithmetic_scan, arithmetic_scan3,
    fixed_scan, arity_exact, bind_ok]
  cases decision : values.val.any exactPredicate <;> simp [negativePre, decision]

theorem inner_none_exact (values : Slice NativeType) :
    exact_op_inner .IsNone values = Result.ok (negativePre values.val) := by
  simp only [exact_op_inner, exact_scan, arithmetic_scan, arithmetic_scan3,
    fixed_scan, arity_exact, bind_ok]
  cases decision : values.val.any exactPredicate <;> simp [negativePre, decision]

theorem inner_presence_exact (values : Slice NativeType) :
    exact_op_inner .IsSome values = Result.ok (negativePre values.val) := by
  simp only [exact_op_inner, exact_scan, arithmetic_scan, arithmetic_scan3,
    fixed_scan, arity_exact, bind_ok]
  cases decision : values.val.any exactPredicate <;> simp [negativePre, decision]

theorem inner_present_exact (values : Slice NativeType) :
    exact_op_inner .Some values = Result.ok (presentPre values.val) := by
  simp only [exact_op_inner, exact_scan, arithmetic_scan, arithmetic_scan3,
    fixed_scan, arity_exact, bind_ok]
  generalize entriesEq : values.val = entries
  cases entries with
  | nil => simp [presentPre, negativePre, arityOf]
  | cons first rest =>
    cases rest with
    | nil => cases first <;> simp [presentPre, negativePre, arityOf, exactPredicate]
    | cons second tail =>
      cases tail <;> simp [presentPre, negativePre, arityOf] <;> split_ifs <;> rfl

theorem op_not_pre (values : Slice NativeType) :
    exact_op .Not values = Result.ok (negativePre values.val) := by
  simp only [exact_op, inner_not_exact, context_scan]
  cases decision : values.val.any exactPredicate <;>
    simp [negativePre, decision, core.option.Option.Insts.CoreOpsTry_traitTry.branch,
      core.option.Option.Insts.CoreOpsTry_traitFromResidualOptionNever.from_residual]

theorem op_none_pre (values : Slice NativeType) :
    exact_op .IsNone values = Result.ok (negativePre values.val) := by
  simp only [exact_op, inner_none_exact, context_scan]
  cases decision : values.val.any exactPredicate <;>
    simp [negativePre, decision, core.option.Option.Insts.CoreOpsTry_traitTry.branch,
      core.option.Option.Insts.CoreOpsTry_traitFromResidualOptionNever.from_residual]

theorem op_presence_pre (values : Slice NativeType) :
    exact_op .IsSome values = Result.ok (negativePre values.val) := by
  simp only [exact_op, inner_presence_exact, context_scan]
  cases decision : values.val.any exactPredicate <;>
    simp [negativePre, decision, core.option.Option.Insts.CoreOpsTry_traitTry.branch,
      core.option.Option.Insts.CoreOpsTry_traitFromResidualOptionNever.from_residual]

theorem op_present_pre (values : Slice NativeType) :
    exact_op .Some values = Result.ok (presentPre values.val) := by
  simp only [exact_op, inner_present_exact, context_scan]
  generalize entriesEq : values.val = entries
  cases entries with
  | nil => simp [presentPre, negativePre, core.option.Option.Insts.CoreOpsTry_traitTry.branch,
      core.option.Option.Insts.CoreOpsTry_traitFromResidualOptionNever.from_residual]
  | cons first rest =>
    cases rest with
    | nil => cases first <;> simp [presentPre, negativePre, exactPredicate,
        core.option.Option.Insts.CoreOpsTry_traitTry.branch,
        core.option.Option.Insts.CoreOpsTry_traitFromResidualOptionNever.from_residual]
    | cons second tail =>
      cases decision : (first :: second :: tail).any exactPredicate <;>
        simp [presentPre, negativePre, decision,
          core.option.Option.Insts.CoreOpsTry_traitTry.branch,
          core.option.Option.Insts.CoreOpsTry_traitFromResidualOptionNever.from_residual]

def publicPresent : List NativeType → NativeOutcome
  | [.Exact _] => .Err .LossyConversion
  | values => rawPresent values

theorem public_not_raw (values : Slice NativeType) :
    type_of_op .Not values = Result.ok (rawNot values.val) := by
  simp only [type_of_op, op_not_pre, not_raw_exact]
  generalize entriesEq : values.val = entries
  cases entries with
  | nil => simp [presentPre, negativePre, publicPresent, rawNot, rawPresence, rawPresent]
  | cons first rest =>
    cases rest with
    | nil => cases first <;> simp [presentPre, negativePre, publicPresent,
        rawNot, rawPresence, rawPresent, exactPredicate]
    | cons second tail =>
      cases first <;> simp [presentPre, negativePre, publicPresent,
        rawNot, rawPresence, rawPresent] <;> split_ifs <;> rfl

theorem public_none_raw (values : Slice NativeType) :
    type_of_op .IsNone values = Result.ok (rawPresence values.val) := by
  simp only [type_of_op, op_none_pre, presence_raw_exact]
  generalize entriesEq : values.val = entries
  cases entries with
  | nil => simp [presentPre, negativePre, publicPresent, rawNot, rawPresence, rawPresent]
  | cons first rest =>
    cases rest with
    | nil => cases first <;> simp [presentPre, negativePre, publicPresent,
        rawNot, rawPresence, rawPresent, exactPredicate]
    | cons second tail =>
      cases first <;> simp [presentPre, negativePre, publicPresent,
        rawNot, rawPresence, rawPresent] <;> split_ifs <;> rfl

theorem public_presence_raw (values : Slice NativeType) :
    type_of_op .IsSome values = Result.ok (rawPresence values.val) := by
  simp only [type_of_op, op_presence_pre, presence_raw_exact]
  generalize entriesEq : values.val = entries
  cases entries with
  | nil => simp [presentPre, negativePre, publicPresent, rawNot, rawPresence, rawPresent]
  | cons first rest =>
    cases rest with
    | nil => cases first <;> simp [presentPre, negativePre, publicPresent,
        rawNot, rawPresence, rawPresent, exactPredicate]
    | cons second tail =>
      cases first <;> simp [presentPre, negativePre, publicPresent,
        rawNot, rawPresence, rawPresent] <;> split_ifs <;> rfl

theorem public_present_raw (values : Slice NativeType) :
    type_of_op .Some values = Result.ok (publicPresent values.val) := by
  simp only [type_of_op, op_present_pre, present_raw_exact]
  generalize entriesEq : values.val = entries
  cases entries with
  | nil => simp [presentPre, negativePre, publicPresent, rawNot, rawPresence, rawPresent]
  | cons first rest =>
    cases rest with
    | nil => cases first <;> simp [presentPre, negativePre, publicPresent,
        rawNot, rawPresence, rawPresent, exactPredicate]
    | cons second tail =>
      cases first <;> simp [presentPre, negativePre, publicPresent,
        rawNot, rawPresence, rawPresent] <;> split_ifs <;> rfl

theorem public_present_model {native : List NativeType} {model : List Core038.Values.Ty}
    (related : List.Forall₂ Represents native model) :
    OutcomeRep (publicPresent native) (Core038.UnaryDispatch.present model) := by
  cases related with
  | nil => rfl
  | cons first rest =>
    cases rest with
    | nil =>
      cases first <;> simp [publicPresent, rawPresent, Core038.UnaryDispatch.present,
        Core038.UnaryTyping.present, OutcomeRep, keepOne,
        alloc.vec.Vec.from, alloc.vec.Vec.val, errorCode, decodeConversion]
      all_goals apply Represents.option
      all_goals constructor
      all_goals assumption
    | cons second tail => cases first <;> rfl

theorem not_exact (values : Slice NativeType) (model : List Core038.Values.Ty)
    (related : List.Forall₂ Represents values.val model) :
    ∃ result, type_of_op .Not values = Result.ok result ∧
      OutcomeRep result (Core038.UnaryTyping.logicalNot model) := by
  exact ⟨rawNot values.val, public_not_raw values, not_model_exact related⟩

theorem none_exact (values : Slice NativeType) (model : List Core038.Values.Ty)
    (related : List.Forall₂ Represents values.val model) :
    ∃ result, type_of_op .IsNone values = Result.ok result ∧
      OutcomeRep result (Core038.UnaryTyping.presence model) := by
  exact ⟨rawPresence values.val, public_none_raw values, presence_model_exact related⟩

theorem presence_exact (values : Slice NativeType) (model : List Core038.Values.Ty)
    (related : List.Forall₂ Represents values.val model) :
    ∃ result, type_of_op .IsSome values = Result.ok result ∧
      OutcomeRep result (Core038.UnaryTyping.presence model) := by
  exact ⟨rawPresence values.val, public_presence_raw values, presence_model_exact related⟩

theorem present_exact (values : Slice NativeType) (model : List Core038.Values.Ty)
    (related : List.Forall₂ Represents values.val model) :
    ∃ result, type_of_op .Some values = Result.ok result ∧
      OutcomeRep result (Core038.UnaryDispatch.present model) := by
  exact ⟨publicPresent values.val, public_present_raw values, public_present_model related⟩

end Core038.TypingDispatch
