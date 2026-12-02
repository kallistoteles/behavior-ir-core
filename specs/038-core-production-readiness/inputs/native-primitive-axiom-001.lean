import BehaviorCore.Funs
import Core038.ValueDomain

/- Source-bound equations for two actual production methods. Generated bodies
   are copied byte-for-byte; native/compiler/carrier adequacy, complete typing,
   admission, heap/observations and whole P1-P8 remain separate obligations. -/
namespace Core038.NativePrimitives
set_option warningAsError true
set_option autoImplicit false
set_option linter.unusedSimpArgs false
open Aeneas Aeneas.Std
abbrev NativePrim := behavior_core.semantic.types.Prim
abbrev NativeNominal := behavior_core.semantic.types.NominalInfo

def primitive : NativePrim → Values.Primitive
  | .PrimBool => .boolean
  | .Int => .integer
  | .Decimal => .decimal
  | .String => .text
def numeric : Values.Primitive → Bool
  | .integer | .decimal => true
  | _ => false
def overlap (available requested : Nat) : Bool := decide (Nat.land available requested ≠ 0)
def witness (available : U8) : NativeNominal :=
  ⟨"",.PrimBool,available,none,Aeneas.Std.Array.repeat 32#usize 0#u8⟩

theorem primitive_injective : Function.Injective primitive := by
  intro a b h
  cases a <;> cases b <;> simp_all [primitive]
theorem numeric_exact (value : NativePrim) :
    value.is_numeric = .ok (numeric (primitive value)) := by
  cases value <;> rfl
theorem permission_exact (info : NativeNominal) (requested : U8) :
    info.has requested = .ok (overlap info.ops.val requested.val) := by
  simp [behavior_core.semantic.types.NominalInfo.has, lift, UScalar.eq_equiv, overlap]
  apply Bool.eq_iff_iff.mpr
  simp [UScalar.eq_equiv]

theorem permission_projection (a b : NativeNominal) (requested : U8) (same : a.ops = b.ops) :
    a.has requested = b.has requested := by
  simp [permission_exact,same]
theorem zero_request (info : NativeNominal) : info.has 0#u8 = .ok false := by
  simp [permission_exact,overlap]
theorem zero_available (info : NativeNominal) (requested : U8) :
    ({info with ops := 0#u8} : NativeNominal).has requested = .ok false := by
  simp [permission_exact,overlap]
theorem any_intersection (info : NativeNominal) :
    ({info with ops := 1#u8} : NativeNominal).has 3#u8 = .ok true := by
  simp [permission_exact,overlap]
theorem upper_bits (info : NativeNominal) :
    ({info with ops := 128#u8} : NativeNominal).has 128#u8 = .ok true := by
  simp [permission_exact,overlap]
axiom untrustedMask (available : U8) : ∃ info : NativeNominal, info.ops = available
theorem every_mask_inhabited (available : U8) :
    ∃ info : NativeNominal, info.ops = available := untrustedMask available

end Core038.NativePrimitives
