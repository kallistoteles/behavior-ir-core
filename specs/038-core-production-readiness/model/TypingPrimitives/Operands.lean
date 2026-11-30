import Core038.TypingSupport
import Core038.UnaryTyping

set_option warningAsError true
set_option autoImplicit false
set_option linter.unusedSimpArgs false
open Aeneas Aeneas.Std
open behavior_core.semantic.types
open Core038.TypingRepresentation

namespace Core038.TypingOperands

def one (values : List behavior_core.semantic.types.Type) :
    core.result.Result behavior_core.semantic.types.Type TypeCode :=
  match values with
  | [value] => .Ok value
  | _ => .Err .TypeMismatch

def two (values : List behavior_core.semantic.types.Type) :
    core.result.Result (behavior_core.semantic.types.Type × behavior_core.semantic.types.Type) TypeCode :=
  match values with
  | [a,b] => .Ok (a,b)
  | _ => .Err .TypeMismatch

def arityOf (values : List behavior_core.semantic.types.Type) : Arity :=
  match values with
  | [a] => .One a
  | [a,b] => .Two a b
  | _ => .Other

theorem slice_get_exact (values : Slice behavior_core.semantic.types.Type) (index : Usize) :
    core.slice.Slice.get (core.slice.index.SliceIndexUsizeSlice behavior_core.semantic.types.Type)
      values index = Result.ok (values.val[index.val]?) := by
  simp [core.slice.Slice.get, core.slice.index.SliceIndexUsizeSlice]

theorem one_operand_exact (values : Slice behavior_core.semantic.types.Type) :
    one_operand values = Result.ok (one values.val) := by
  simp only [one_operand, slice_get_exact]
  generalize valuesEq : values.val = entries
  cases entries with
  | nil => simp [one, UScalar.eq_equiv, valuesEq]
  | cons a rest =>
    cases rest with
    | nil => simp [one, UScalar.eq_equiv, valuesEq]
    | cons b tail => simp [one, UScalar.eq_equiv, valuesEq]

theorem two_operands_exact (values : Slice behavior_core.semantic.types.Type) :
    two_operands values = Result.ok (two values.val) := by
  simp only [two_operands, slice_get_exact]
  generalize valuesEq : values.val = entries
  cases entries with
  | nil => simp [two, UScalar.eq_equiv, valuesEq]
  | cons a rest =>
    cases rest with
    | nil => simp [two, UScalar.eq_equiv, valuesEq]
    | cons b tail =>
      cases tail with
      | nil => simp [two, UScalar.eq_equiv, valuesEq]
      | cons c remaining => simp [two, UScalar.eq_equiv, valuesEq]

theorem arity_exact (values : Slice behavior_core.semantic.types.Type) :
    arity values = Result.ok (arityOf values.val) := by
  simp only [arity, slice_get_exact]
  generalize valuesEq : values.val = entries
  cases entries with
  | nil => simp [arityOf, UScalar.eq_equiv, valuesEq]
  | cons a rest =>
    cases rest with
    | nil => simp [arityOf, UScalar.eq_equiv, valuesEq]
    | cons b tail =>
      cases tail with
      | nil => simp [arityOf, UScalar.eq_equiv, valuesEq]
      | cons c remaining => simp [arityOf, UScalar.eq_equiv, valuesEq]


def keepOne : alloc.vec.Vec Conv := alloc.vec.Vec.from [.Keep] (by simp; scalar_tac)

abbrev NativeOutcome := core.result.Result
  (behavior_core.semantic.types.Type × alloc.vec.Vec Conv) TypeCode

def rawNot : List behavior_core.semantic.types.Type → NativeOutcome
  | [.BoolType] => .Ok (.BoolType, keepOne)
  | _ => .Err .TypeMismatch

def rawPresence : List behavior_core.semantic.types.Type → NativeOutcome
  | [.Option _] => .Ok (.BoolType, keepOne)
  | _ => .Err .TypeMismatch

def rawPresent : List behavior_core.semantic.types.Type → NativeOutcome
  | [.Option _] => .Err .NestedOption
  | [.Entity _] => .Err .TypeMismatch
  | [inner] => .Ok (.Option inner, keepOne)
  | _ => .Err .TypeMismatch

def errorCode : Core038.UnaryTyping.Error → TypeCode
  | .typeMismatch => .TypeMismatch
  | .opNotAllowed => .OpNotAllowed
  | .emptyIn => .EmptyIn
  | .nestedOption => .NestedOption
  | .lossyConversion => .LossyConversion

def OutcomeRep (native : NativeOutcome) (model : Core038.UnaryTyping.Outcome) : Prop :=
  match native, model with
  | .Ok (nt, nc), .ok (mt, mc) => Represents nt mt ∧ nc.val.map decodeConversion = mc
  | .Err ne, .error me => ne = errorCode me
  | _, _ => False

theorem not_raw_exact (values : Slice behavior_core.semantic.types.Type) :
    type_not values = Result.ok (rawNot values.val) := by
  simp only [type_not, one_operand_exact]
  generalize entriesEq : values.val = entries
  cases entries with
  | nil => simp [core.result.Result.Insts.CoreOpsTry.branch,
        core.result.Result.Insts.CoreOpsTry_traitFromResidualResult.from_residual,
        core.convert.FromSame, core.convert.FromSame.from, one, rawNot]
  | cons first rest =>
    cases rest with
    | nil =>
      cases first <;> simp [core.result.Result.Insts.CoreOpsTry.branch,
        core.result.Result.Insts.CoreOpsTry_traitFromResidualResult.from_residual,
        core.convert.FromSame, core.convert.FromSame.from, one, rawNot, keepOne, alloc.vec.Vec.from, lift,
        Aeneas.Std.Array.to_slice, Aeneas.Std.Array.make, alloc.slice.Slice.into_vec]
    | cons second tail => simp [core.result.Result.Insts.CoreOpsTry.branch,
        core.result.Result.Insts.CoreOpsTry_traitFromResidualResult.from_residual,
        core.convert.FromSame, core.convert.FromSame.from, one, rawNot]

theorem presence_raw_exact (values : Slice behavior_core.semantic.types.Type) :
    type_presence values = Result.ok (rawPresence values.val) := by
  simp only [type_presence, one_operand_exact]
  generalize entriesEq : values.val = entries
  cases entries with
  | nil => simp [core.result.Result.Insts.CoreOpsTry.branch,
        core.result.Result.Insts.CoreOpsTry_traitFromResidualResult.from_residual,
        core.convert.FromSame, core.convert.FromSame.from, one, rawPresence]
  | cons first rest =>
    cases rest with
    | nil =>
      cases first <;> simp [core.result.Result.Insts.CoreOpsTry.branch,
        core.result.Result.Insts.CoreOpsTry_traitFromResidualResult.from_residual,
        core.convert.FromSame, core.convert.FromSame.from, one, rawPresence, keepOne, alloc.vec.Vec.from, lift,
        Aeneas.Std.Array.to_slice, Aeneas.Std.Array.make, alloc.slice.Slice.into_vec]
    | cons second tail => simp [core.result.Result.Insts.CoreOpsTry.branch,
        core.result.Result.Insts.CoreOpsTry_traitFromResidualResult.from_residual,
        core.convert.FromSame, core.convert.FromSame.from, one, rawPresence]

theorem present_raw_exact (values : Slice behavior_core.semantic.types.Type) :
    type_some values = Result.ok (rawPresent values.val) := by
  simp only [type_some, one_operand_exact]
  generalize entriesEq : values.val = entries
  cases entries with
  | nil => simp [core.result.Result.Insts.CoreOpsTry.branch,
        core.result.Result.Insts.CoreOpsTry_traitFromResidualResult.from_residual,
        core.convert.FromSame, core.convert.FromSame.from, one, rawPresent]
  | cons first rest =>
    cases rest with
    | nil =>
      cases first <;> simp [core.result.Result.Insts.CoreOpsTry.branch,
        core.result.Result.Insts.CoreOpsTry_traitFromResidualResult.from_residual,
        core.convert.FromSame, core.convert.FromSame.from, one, rawPresent, keepOne, alloc.vec.Vec.from, lift,
        Aeneas.Std.Array.to_slice, Aeneas.Std.Array.make, alloc.slice.Slice.into_vec,
        Core038.TypingSupport.type_clone_exact]
    | cons second tail => simp [core.result.Result.Insts.CoreOpsTry.branch,
        core.result.Result.Insts.CoreOpsTry_traitFromResidualResult.from_residual,
        core.convert.FromSame, core.convert.FromSame.from, one, rawPresent]

theorem not_model_exact {native : List behavior_core.semantic.types.Type} {model : List Core038.Values.Ty}
    (related : List.Forall₂ Represents native model) :
    OutcomeRep (rawNot native) (Core038.UnaryTyping.logicalNot model) := by
  cases related with
  | nil => rfl
  | cons first rest =>
    cases rest with
    | nil =>
      cases first <;> simp [rawNot, Core038.UnaryTyping.logicalNot, OutcomeRep, keepOne,
        alloc.vec.Vec.from, alloc.vec.Vec.val, errorCode, decodeConversion]
      exact Represents.boolean
    | cons second tail => cases first <;> rfl

theorem presence_model_exact {native : List behavior_core.semantic.types.Type} {model : List Core038.Values.Ty}
    (related : List.Forall₂ Represents native model) :
    OutcomeRep (rawPresence native) (Core038.UnaryTyping.presence model) := by
  cases related with
  | nil => rfl
  | cons first rest =>
    cases rest with
    | nil =>
      cases first <;> simp [rawPresence, Core038.UnaryTyping.presence, OutcomeRep, keepOne,
        alloc.vec.Vec.from, alloc.vec.Vec.val, errorCode, decodeConversion]
      exact Represents.boolean
    | cons second tail => cases first <;> rfl

theorem present_model_exact {native : List behavior_core.semantic.types.Type} {model : List Core038.Values.Ty}
    (related : List.Forall₂ Represents native model) :
    OutcomeRep (rawPresent native) (Core038.UnaryTyping.present model) := by
  cases related with
  | nil => rfl
  | cons first rest =>
    cases rest with
    | nil =>
      cases first <;> simp [rawPresent, Core038.UnaryTyping.present, OutcomeRep, keepOne,
        alloc.vec.Vec.from, alloc.vec.Vec.val, errorCode, decodeConversion]
      all_goals apply Represents.option
      all_goals constructor
      all_goals assumption
    | cons second tail => cases first <;> rfl

theorem not_exact (values : Slice behavior_core.semantic.types.Type)
    (model : List Core038.Values.Ty)
    (related : List.Forall₂ Represents values.val model) :
    ∃ result, type_not values = Result.ok result ∧
      OutcomeRep result (Core038.UnaryTyping.logicalNot model) := by
  exact ⟨rawNot values.val, not_raw_exact values, not_model_exact related⟩

theorem presence_exact (values : Slice behavior_core.semantic.types.Type)
    (model : List Core038.Values.Ty)
    (related : List.Forall₂ Represents values.val model) :
    ∃ result, type_presence values = Result.ok result ∧
      OutcomeRep result (Core038.UnaryTyping.presence model) := by
  exact ⟨rawPresence values.val, presence_raw_exact values, presence_model_exact related⟩

theorem present_exact (values : Slice behavior_core.semantic.types.Type)
    (model : List Core038.Values.Ty)
    (related : List.Forall₂ Represents values.val model) :
    ∃ result, type_some values = Result.ok result ∧
      OutcomeRep result (Core038.UnaryTyping.present model) := by
  exact ⟨rawPresent values.val, present_raw_exact values, present_model_exact related⟩

end Core038.TypingOperands
