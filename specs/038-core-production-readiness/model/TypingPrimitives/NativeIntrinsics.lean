import Core038.ByteEquality
import Core038.NativeEqualityOrder

set_option warningAsError true
set_option autoImplicit false
open Aeneas Aeneas.Std behavior_core.semantic.types

/- Explicit functional contracts at the ordinary compiler boundary. Lists denote
   complete initialized readable spans, not pointer validity certificates. The
   source caller must establish that interpretation and the fixed array widths.
   No equation for an application's result is assumed. -/
namespace Core038.NativeIntrinsics
open Core038.ByteEquality

structure Operations where
  compareBytes : List UInt8 → List UInt8 → Int
  raw32 : List UInt8 → List UInt8 → Bool

structure Contract (ops : Operations) : Prop where
  compare_zero : ∀ a b, a.length = b.length →
    (ops.compareBytes a b = 0 ↔ a = b)
  raw32_exact : ∀ a b, a.length = 32 → b.length = 32 →
    ops.raw32 a b = decide (a = b)

/- A witness shows that the primitive contract is consistent; it is not a
   statement that this reference function is the compiler implementation. -/
def referenceOperations : Operations :=
  ⟨fun a b => if a = b then 0 else 1, fun a b => decide (a = b)⟩

theorem contract_consistent : Contract referenceOperations := by
  constructor
  · intro a b _; simp [referenceOperations]
  · intro a b _ _; rfl

def spanEq (ops : Operations) (a b : List UInt8) : Bool :=
  if a.length = b.length then decide (ops.compareBytes a b = 0) else false

theorem span_exact (ops : Operations) (valid : Contract ops) (a b : List UInt8) :
    spanEq ops a b = decide (a = b) := by
  by_cases sameLength : a.length = b.length
  · simp [spanEq, sameLength, valid.compare_zero a b sameLength]
  · have different : a ≠ b := by intro same; subst same; exact sameLength rfl
    simp [spanEq, sameLength, different]

/- Actual derive order: ops first, then name, primitive, scale, digest. All child
   operations here are pure total functions, an explicit restriction. -/
def nominalAlgorithm (ops : Operations) (a b : NominalView) : Bool :=
  ((((decide (a.operations = b.operations) && spanEq ops a.nameBytes b.nameBytes) &&
    decide (a.underlying = b.underlying)) && decide (a.scale = b.scale)) &&
    ops.raw32 a.hashBytes b.hashBytes)

theorem nominal_model (ops : Operations) (valid : Contract ops) (a b : NominalView)
    (ha : a.hashBytes.length = 32) (hb : b.hashBytes.length = 32) :
    nominalAlgorithm ops a b = nominalEq a b := by
  simp only [nominalAlgorithm, nominalEq, span_exact ops valid,
    valid.raw32_exact a.hashBytes b.hashBytes ha hb, slice_eq_exact, byte_eq_exact]
  exact Core038.NativeEqualityOrder.pure_order _ _ _ _ _

theorem nominal_payload (ops : Operations) (valid : Contract ops) (a b : NominalInfo) :
    nominalAlgorithm ops (nominalView a) (nominalView b) = decide (a = b) := by
  rw [nominal_model ops valid _ _ (nominal_hash_width a) (nominal_hash_width b),
    nominal_payload_exact]

def enumAlgorithm (ops : Operations) (a b : EnumView) : Bool :=
  spanEq ops a.nameBytes b.nameBytes &&
    listEqBy (spanEq ops) a.memberBytes b.memberBytes &&
    ops.raw32 a.hashBytes b.hashBytes

theorem enum_model (ops : Operations) (valid : Contract ops) (a b : EnumView)
    (ha : a.hashBytes.length = 32) (hb : b.hashBytes.length = 32) :
    enumAlgorithm ops a b = decide (a = b) := by
  have members := list_eq_exact (spanEq ops) (span_exact ops valid) a.memberBytes b.memberBytes
  cases a; cases b
  simp_all [enumAlgorithm, span_exact ops valid, EnumView.mk.injEq, Bool.and_assoc,
    valid.raw32_exact]

theorem enum_payload (ops : Operations) (valid : Contract ops) (a b : EnumInfo) :
    enumAlgorithm ops (enumView a) (enumView b) = decide (a = b) := by
  have exactView := enum_model ops valid (enumView a) (enumView b)
    (enum_hash_width a) (enum_hash_width b)
  have projection := enum_payload_exact a b
  rw [enum_view_eq_exact] at projection
  exact exactView.trans projection

end Core038.NativeIntrinsics
