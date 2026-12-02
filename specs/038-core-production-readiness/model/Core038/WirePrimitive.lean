import BehaviorCore.Funs
import Core038.DeclarationValidation

/- Full data-level bridge for the actual extracted wire primitive classifier.
   Generated production bodies are unmodified. Decoder/admission, native heap,
   compiler/cfg adequacy and whole P1/P2 remain separate obligations. -/
namespace Core038.WirePrimitive
set_option warningAsError true
set_option autoImplicit false
abbrev NativeWire := behavior_core.wire.WType
abbrev NativePrimitive := behavior_core.semantic.types.Prim
open Core038.TypeResolution Core038.Values

def wire : NativeWire → WireType
  | .Bool => .boolean
  | .Int => .integer
  | .Decimal => .decimal
  | .String => .text
  | .Option inner => .option (wire inner)
  | behavior_core.wire.WType.Enum enumName => .enumeration enumName
  | .Nominal payloadName => .nominal payloadName
  | .Exact payloadName => .exact payloadName
  | .Id entity => .identifier entity
  | .Ref entity => .reference entity
  | .Entity payloadName => .entity payloadName

def nativeWire : WireType → NativeWire
  | .boolean => .Bool
  | .integer => .Int
  | .decimal => .Decimal
  | .text => .String
  | .option inner => .Option (nativeWire inner)
  | .enumeration enumName => behavior_core.wire.WType.Enum enumName
  | .nominal payloadName => .Nominal payloadName
  | .exact payloadName => .Exact payloadName
  | .identifier entity => .Id entity
  | .reference entity => .Ref entity
  | .entity payloadName => .Entity payloadName

def primitive : NativePrimitive → Primitive
  | .PrimBool => .boolean
  | .Int => .integer
  | .Decimal => .decimal
  | .String => .text

def nativePrimitive : Primitive → NativePrimitive
  | .boolean => .PrimBool
  | .integer => .Int
  | .decimal => .Decimal
  | .text => .String

theorem native_wire_roundtrip (value : NativeWire) : nativeWire (wire value) = value := by
  induction value <;> simp_all [wire, nativeWire]

theorem model_wire_roundtrip (value : WireType) : wire (nativeWire value) = value := by
  induction value <;> simp_all [wire, nativeWire]

theorem wire_injective : Function.Injective wire := by
  intro a b same
  have equal := congrArg nativeWire same
  simpa only [native_wire_roundtrip] using equal

theorem wire_surjective : Function.Surjective wire := by
  intro value
  exact ⟨nativeWire value, model_wire_roundtrip value⟩

theorem native_primitive_roundtrip (value : NativePrimitive) : nativePrimitive (primitive value) = value := by
  cases value <;> rfl

theorem model_primitive_roundtrip (value : Primitive) : primitive (nativePrimitive value) = value := by
  cases value <;> rfl

theorem classification_exact (value : NativeWire) :
    behavior_core.admit.resolve.prim_of value =
      Aeneas.Std.Result.ok ((Core038.DeclarationValidation.wirePrimitive (wire value)).map nativePrimitive) := by
  cases value <;> rfl

theorem related_classification (value : NativeWire) (model : WireType) (related : wire value = model) :
    behavior_core.admit.resolve.prim_of value =
      Aeneas.Std.Result.ok ((Core038.DeclarationValidation.wirePrimitive model).map nativePrimitive) := by
  rw [← related]
  exact classification_exact value

theorem nonprimitive_rejected (value : NativeWire)
    (notPrimitive : Core038.DeclarationValidation.wirePrimitive (wire value) = none) :
    behavior_core.admit.resolve.prim_of value = Aeneas.Std.Result.ok none := by
  simp [classification_exact, notPrimitive]

end Core038.WirePrimitive
