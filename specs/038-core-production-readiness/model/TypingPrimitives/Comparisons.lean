import Core038.TypingOperands
import Core038.ComparisonTyping

set_option warningAsError true
set_option autoImplicit false
set_option linter.unusedSimpArgs false
open Aeneas Aeneas.Std behavior_core.semantic.types
open Core038.TypingRepresentation Core038.TypingOperands

namespace Core038.TypingComparisons

abbrev NativeType := behavior_core.semantic.types.Type

theorem nominal_equality_reflected
    {a b : NominalInfo} {ma mb : Core038.Values.NominalDecl}
    (ha : NominalRep a ma) (hb : NominalRep b mb) : a = b ↔ ma = mb := by
  constructor
  · intro h; subst h; exact nominal_model_unique ha hb
  · intro h; subst h; exact nominal_native_unique ha hb

def rawNominalPair (a b : NativeType) : Option (alloc.sync.Arc NominalInfo) :=
  match a, b with
  | .Nominal x, .Nominal y => if x.value = y.value then some x else none
  | _, _ => none

theorem nominal_pair_raw (a b : NativeType) :
    nominal_pair a b = Result.ok (rawNominalPair a b) := by
  cases a <;> cases b <;>
    simp [nominal_pair, rawNominalPair, alloc.sync.Arc.Insts.CoreCmpPartialEqArc.eq,
      Core038.TypingIdentity.nominal_eq_exact]
  split_ifs <;> rfl

def modelNominalPair (a b : Core038.Values.Ty) : Option Core038.Values.NominalDecl :=
  match a, b with
  | .nominal x, .nominal y => if x = y then some x else none
  | _, _ => none

def NominalOptionRep (native : Option (alloc.sync.Arc NominalInfo))
    (model : Option Core038.Values.NominalDecl) : Prop :=
  match native, model with
  | none, none => True
  | some n, some m => NominalRep n.value m
  | _, _ => False

theorem nominal_options_related
    (a b : alloc.sync.Arc NominalInfo) (ma mb : Core038.Values.NominalDecl)
    (ha : NominalRep a.value ma) (hb : NominalRep b.value mb) :
    NominalOptionRep (if a.value = b.value then some a else none)
      (if ma = mb then some ma else none) := by
  have same := nominal_equality_reflected ha hb
  by_cases h : ma = mb
  · rw [ite_eq_left (same.mpr h), ite_eq_left h]
    exact ha
  · have different : a.value ≠ b.value := fun equal => h (same.mp equal)
    simp [h, different, NominalOptionRep]

theorem nominal_pair_model {a b : NativeType} {ma mb : Core038.Values.Ty}
    (ha : Represents a ma) (hb : Represents b mb) :
    NominalOptionRep (rawNominalPair a b) (modelNominalPair ma mb) := by
  cases ha <;> cases hb <;> simp [rawNominalPair, modelNominalPair, NominalOptionRep]
  apply nominal_options_related <;> assumption

theorem nominal_pair_exact {a b : NativeType} {ma mb : Core038.Values.Ty}
    (ha : Represents a ma) (hb : Represents b mb) :
    ∃ result, nominal_pair a b = Result.ok result ∧
      NominalOptionRep result (modelNominalPair ma mb) := by
  exact ⟨rawNominalPair a b, nominal_pair_raw a b, nominal_pair_model ha hb⟩

end Core038.TypingComparisons
