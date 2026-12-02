import BehaviorCore.Funs
import Core038.ValueDomain

/- Exact data-level classification for the unmodified production command
   helper. Arc and scalar carriers are explicit logical views, not native
   memory/compiler/library correspondence. Metadata relations retain every
   field; command construction and complete admission remain separate. -/
namespace Core038.CommandScalar
set_option warningAsError true
set_option autoImplicit false
open Core038.Values
abbrev NativeTy := behavior_core.semantic.types.Type

def supported : Ty → Bool
  | .option inner => !isOption inner && supported inner
  | .entity _ | .exact _ => false
  | _ => true

def nativeOption : NativeTy → Bool
  | .Option _ => true
  | _ => false

def nativeSupported : NativeTy → Bool
  | .Option inner => !nativeOption inner && nativeSupported inner
  | .Entity _ | .Exact _ => false
  | _ => true

def primitive : behavior_core.semantic.types.Prim → Primitive
  | .PrimBool => .boolean
  | .Int => .integer
  | .Decimal => .decimal
  | .String => .text

def permissionMask (value : Permissions) : Nat :=
  (if value.order then 1 else 0) + (if value.add then 2 else 0) +
    (if value.scale then 4 else 0) + (if value.ratio then 8 else 0)

structure NominalRep (native : behavior_core.semantic.types.NominalInfo) (model : NominalDecl) : Prop where
  name_eq : native.name = model.name
  primitive_eq : primitive native.underlying = model.underlying
  operations_eq : native.ops.val = permissionMask model.operations
  scale_eq : native.scale.map (fun value => value.val) = model.scale
  digest_eq : native.hash.val.map (fun value => value.val) = model.digest.map UInt8.toNat

structure EnumRep (native : behavior_core.semantic.types.EnumInfo) (model : EnumDecl) : Prop where
  name_eq : native.name = model.name
  members_eq : native.values.val = model.members
  digest_eq : native.hash.val.map (fun value => value.val) = model.digest.map UInt8.toNat

inductive UnitRep : behavior_core.semantic.types.Unit → QuantityUnit → Prop where
  | dimensionless : UnitRep .Dimensionless .dimensionless
  | nominal {native : alloc.sync.Arc behavior_core.semantic.types.NominalInfo} {model : NominalDecl}
      (metadata : NominalRep native.value model) : UnitRep (.Nominal native) (.nominal model)

inductive Represents : NativeTy → Ty → Prop where
  | boolean : Represents .Bool .boolean
  | integer : Represents .Int .integer
  | decimal : Represents .Decimal .decimal
  | text : Represents .String .text
  | option {native model} (inner : Represents native model) : Represents (.Option native) (.option model)
  | enumeration {native : alloc.sync.Arc behavior_core.semantic.types.EnumInfo} {model : EnumDecl}
      (metadata : EnumRep native.value model) : Represents (.Enum native) (.enumeration model)
  | nominal {native : alloc.sync.Arc behavior_core.semantic.types.NominalInfo} {model : NominalDecl}
      (metadata : NominalRep native.value model) : Represents (.Nominal native) (.nominal model)
  | exact {native model} (unit : UnitRep native model) : Represents (.Exact native) (.exact model)
  | identifier (label : String) : Represents (.Id label) (.identifier label)
  | entity (label : String) : Represents (.Entity label) (.entity label)

theorem native_classification (value : NativeTy) :
    behavior_core.commands.supported_scalar value = Aeneas.Std.Result.ok (nativeSupported value) := by
  induction value with
  | Option inner ih =>
    cases inner <;> simp_all [behavior_core.commands.supported_scalar, nativeSupported, nativeOption]
  | _ => simp [behavior_core.commands.supported_scalar, nativeSupported]

theorem option_shape (native : NativeTy) (model : Ty) (related : Represents native model) :
    nativeOption native = isOption model := by
  cases related <;> rfl

theorem classification_preserved (native : NativeTy) (model : Ty) (related : Represents native model) :
    nativeSupported native = supported model := by
  induction related with
  | option inner ih => simp [nativeSupported, supported, option_shape _ _ inner, ih]
  | _ => rfl

theorem related_classification (native : NativeTy) (model : Ty) (related : Represents native model) :
    behavior_core.commands.supported_scalar native = Aeneas.Std.Result.ok (supported model) := by
  rw [native_classification, classification_preserved native model related]

end Core038.CommandScalar
