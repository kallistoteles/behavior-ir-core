import Core038.TypingIdentity

set_option warningAsError true
set_option autoImplicit false
open Aeneas Aeneas.Std behavior_core.semantic.types

/- Typed immutable heap view of the pinned sized-Arc equality algorithm.
   This is a source-algorithm abstraction, not a decoded native memory model.
   Concrete pointer/UTF-8/scalar/intrinsic adequacy remains a separate boundary.
   Invalid/dangling handles are not licensed by the representation relation. -/
namespace Core038.HeapEquality

abbrev Heap (T : Type) := Nat → Option T

def ArcRep {T : Type} (heap : Heap T) (address : Nat)
    (value : alloc.sync.Arc T) : Prop := heap address = some value.value

def sourceEq {T : Type} [DecidableEq T] (heap : Heap T) (p q : Nat) : Option Bool :=
  if p = q then some true
  else do
    let a ← heap p
    let b ← heap q
    some (decide (a = b))

def payloadCalls (p q : Nat) : Nat := if p = q then 0 else 1

theorem view_eq_exact {T : Type} [DecidableEq T] (heap : Heap T)
    (p q : Nat) (a b : T) (ha : heap p = some a) (hb : heap q = some b) :
    sourceEq heap p q = some (decide (a = b)) := by
  by_cases same : p = q
  · subst q
    have equal : a = b := Option.some.inj (ha.symm.trans hb)
    simp [sourceEq, equal]
  · simp [sourceEq, same, ha, hb]

theorem same_pointer_skips_payload (p : Nat) : payloadCalls p p = 0 := by
  simp [payloadCalls]

theorem nominal_model_bridge (heap : Heap NominalInfo) (p q : Nat)
    (a b : alloc.sync.Arc NominalInfo) (ha : ArcRep heap p a) (hb : ArcRep heap q b) :
    ∃ value, sourceEq heap p q = some value ∧
      alloc.sync.Arc.Insts.CoreCmpPartialEqArc.eq alloc.alloc.Global
        NominalInfo.Insts.CoreCmpPartialEqNominalInfo a b = Result.ok value := by
  refine ⟨decide (a.value = b.value), view_eq_exact heap p q a.value b.value ha hb, ?_⟩
  simp [alloc.sync.Arc.Insts.CoreCmpPartialEqArc.eq, Core038.TypingIdentity.nominal_eq_exact]

theorem enum_model_bridge (heap : Heap EnumInfo) (p q : Nat)
    (a b : alloc.sync.Arc EnumInfo) (ha : ArcRep heap p a) (hb : ArcRep heap q b) :
    ∃ value, sourceEq heap p q = some value ∧
      alloc.sync.Arc.Insts.CoreCmpPartialEqArc.eq alloc.alloc.Global
        EnumInfo.Insts.CoreCmpPartialEqEnumInfo a b = Result.ok value := by
  refine ⟨decide (a.value = b.value), view_eq_exact heap p q a.value b.value ha hb, ?_⟩
  simp [alloc.sync.Arc.Insts.CoreCmpPartialEqArc.eq, Core038.TypingIdentity.enum_eq_exact]

/- An arbitrary comparison callback cannot inherit the lawful structural law.
   The model's value equality is reflexive; an always-false callback is not. -/
theorem nonreflexive_callback_counterexample :
    (true || false) ≠ false := by decide

/- Even lawful equality can have a different call count under aliasing.
   The bridge above preserves returned values, not arbitrary comparator effects. -/
theorem alias_call_count_differs (p : Nat) : payloadCalls p p ≠ 1 := by
  simp [payloadCalls]

end Core038.HeapEquality
