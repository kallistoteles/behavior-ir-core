import BehaviorCore.Funs

set_option warningAsError true
set_option linter.unusedSimpArgs false

open Aeneas Aeneas.Std
open behavior_core.semantic.types

namespace Core038.TypingIdentity

deriving instance DecidableEq for alloc.sync.Arc
deriving instance DecidableEq for Prim
deriving instance DecidableEq for NominalInfo
deriving instance DecidableEq for EnumInfo
deriving instance DecidableEq for QuantityUnit
deriving instance DecidableEq for behavior_core.semantic.types.Type

theorem list_eq_exact {α : Type} [DecidableEq α] (a b : List α)
    (sameLength : a.length = b.length) :
    List.allM (fun (x, y) => Result.ok (decide (x = y))) (a.zip b) =
      Result.ok (decide (a = b)) := by
  induction a generalizing b with
  | nil =>
    cases b <;> simp_all [List.allM, pure]
  | cons x xs ih =>
    cases b with
    | nil => simp_all
    | cons y ys =>
      simp only [List.length_cons, Nat.add_right_cancel_iff] at sameLength
      by_cases h : x = y <;> simp [List.allM, pure, ih ys sameLength, h]

theorem prim_eq_exact (a b : Prim) :
    Prim.Insts.CoreCmpPartialEqPrim.eq a b = Result.ok (decide (a = b)) := by
  cases a <;> cases b <;> simp [Prim.Insts.CoreCmpPartialEqPrim.eq, Discriminant.read_discriminant, Prim.read_discriminant]

theorem option_byte_eq_exact (a b : Option U8) :
    core.option.Option.Insts.CoreCmpPartialEqOption.eq core.cmp.PartialEqU8 a b =
      Result.ok (decide (a = b)) := by
  cases a <;> cases b <;>
    simp [core.option.Option.Insts.CoreCmpPartialEqOption.eq,
      core.cmp.PartialEqU8, core.cmp.impls.PartialEqU8.eq, liftFun2]

theorem array_byte_eq_exact {N : Usize} (a b : Array U8 N) :
    core.array.equality.PartialEqArray.eq core.cmp.PartialEqU8 a b =
      Result.ok (decide (a = b)) := by
  have lengths : a.val.length = b.val.length := by simp
  simp only [core.array.equality.PartialEqArray.eq, Array.length, Array.property, ↓reduceIte]
  calc
    _ = List.allM (fun (x, y) => Result.ok (decide (x = y))) (a.val.zip b.val) := by
      congr 1
      funext pair
      rcases pair with ⟨x, y⟩
      simp [core.cmp.impls.PartialEqU8.ne, liftFun2, UScalar.eq_equiv]
    _ = Result.ok (decide (a.val = b.val)) := list_eq_exact a.val b.val lengths
    _ = _ := by simp only [Array.eq_iff]

theorem vec_string_eq_exact (a b : alloc.vec.Vec String) :
    alloc.vec.partial_eq.PartialEqVec.eq
      behavior_core.alloc.string.String.Insts.CoreCmpPartialEqString a b =
      Result.ok (decide (a = b)) := by
  simp only [alloc.vec.partial_eq.PartialEqVec.eq]
  by_cases h : a.length = b.length
  · rw [ite_eq_left h]
    change List.allM (fun (x : String × String) => Result.ok (decide (x.1 = x.2)))
      (a.val.zip b.val) = Result.ok (decide (a = b))
    rw [list_eq_exact a.val b.val h]
    simp only [alloc.vec.Vec.eq_iff]
  · rw [ite_eq_right h]
    have different : a ≠ b := by intro equal; subst equal; exact h rfl
    simp [different]

theorem nominal_eq_exact (a b : NominalInfo) :
    NominalInfo.Insts.CoreCmpPartialEqNominalInfo.eq a b =
      Result.ok (decide (a = b)) := by
  cases a; cases b
  simp [NominalInfo.Insts.CoreCmpPartialEqNominalInfo.eq,
    _root_.alloc.string.String.Insts.CoreCmpPartialEqString.eq,
    prim_eq_exact, option_byte_eq_exact, array_byte_eq_exact]
  repeat' (first | split <;> simp_all)

theorem enum_eq_exact (a b : EnumInfo) :
    EnumInfo.Insts.CoreCmpPartialEqEnumInfo.eq a b =
      Result.ok (decide (a = b)) := by
  cases a; cases b
  simp [EnumInfo.Insts.CoreCmpPartialEqEnumInfo.eq,
    _root_.alloc.string.String.Insts.CoreCmpPartialEqString.eq,
    vec_string_eq_exact, array_byte_eq_exact]
  repeat' (first | split <;> simp_all)

theorem arc_eq_iff {α : Type} (a b : alloc.sync.Arc α) : a = b ↔ a.value = b.value := by
  cases a; cases b; simp

theorem unit_eq_exact (a b : QuantityUnit) :
    behavior_core.semantic.types.Unit.Insts.CoreCmpPartialEqUnit.eq a b =
      Result.ok (decide (a = b)) := by
  cases a <;> cases b <;>
    simp [behavior_core.semantic.types.Unit.Insts.CoreCmpPartialEqUnit.eq,
      _root_.alloc.sync.Arc.Insts.CoreCmpPartialEqArc.eq,
      NominalInfo.Insts.CoreCmpPartialEqNominalInfo, nominal_eq_exact,
      Discriminant.read_discriminant, QuantityUnit.read_discriminant, arc_eq_iff]

theorem type_eq_exact (a b : behavior_core.semantic.types.Type) :
    behavior_core.semantic.types.Type.Insts.CoreCmpPartialEqType.eq a b =
      Result.ok (decide (a = b)) := by
  induction a generalizing b with
  | Option inner ih =>
    cases b <;>
      simp [behavior_core.semantic.types.Type.Insts.CoreCmpPartialEqType.eq, ih, Discriminant.read_discriminant, behavior_core.semantic.types.Type.read_discriminant]
  | _ =>
    cases b <;>
      simp [behavior_core.semantic.types.Type.Insts.CoreCmpPartialEqType.eq,
        _root_.alloc.sync.Arc.Insts.CoreCmpPartialEqArc.eq,
        NominalInfo.Insts.CoreCmpPartialEqNominalInfo,
        EnumInfo.Insts.CoreCmpPartialEqEnumInfo,
        _root_.alloc.string.String.Insts.CoreCmpPartialEqString.eq,
        nominal_eq_exact, enum_eq_exact, unit_eq_exact, Discriminant.read_discriminant, behavior_core.semantic.types.Type.read_discriminant, arc_eq_iff]

/- Complete raw declaration equality: no mask/scale truncation, pointer identity
   or injectivity assumption about hashes. This model-level law does not admit
   the Rust heap, library, compiler or analysis configuration. -/
def conversion (expected actual : behavior_core.semantic.types.Type) : Option Conv :=
  if expected = actual then some .Keep
  else match expected, actual with
    | .Decimal, .Int => some .ToDecimal
    | .Option inner, value => if inner = value then some .Some else none
    | _, _ => none

theorem result_ite {α : Type} (p : Prop) [Decidable p] (a b : α) :
    (if p then Result.ok a else Result.ok b) = Result.ok (if p then a else b) := by
  by_cases h : p <;> simp [h]

theorem coerce_exact (a b : behavior_core.semantic.types.Type) :
    behavior_core.semantic.types.coerce a b = Result.ok (conversion a b) := by
  simp only [behavior_core.semantic.types.coerce, type_eq_exact]
  cases a <;> cases b <;> simp [conversion, result_ite]

end Core038.TypingIdentity
