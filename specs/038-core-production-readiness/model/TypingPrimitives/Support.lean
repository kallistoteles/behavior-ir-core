import Core038.TypingRepresentation
import Core038.TypingOperators

set_option warningAsError true
set_option autoImplicit false
set_option linter.unusedSimpArgs false

open Aeneas Aeneas.Std
open behavior_core.semantic.types
open Core038.TypingRepresentation

namespace Core038.TypingSupport

theorem unit_clone_exact (value : QuantityUnit) :
    behavior_core.semantic.types.Unit.Insts.CoreCloneClone.clone value = Result.ok value := by
  cases value <;> simp [behavior_core.semantic.types.Unit.Insts.CoreCloneClone.clone,
    _root_.alloc.sync.Arc.Insts.CoreCloneClone.clone]

theorem type_clone_exact (value : behavior_core.semantic.types.Type) :
    behavior_core.semantic.types.Type.Insts.CoreCloneClone.clone value = Result.ok value := by
  induction value with
  | Option inner ih => simp [behavior_core.semantic.types.Type.Insts.CoreCloneClone.clone, ih]
  | _ => simp [behavior_core.semantic.types.Type.Insts.CoreCloneClone.clone,
      _root_.alloc.sync.Arc.Insts.CoreCloneClone.clone,
      _root_.alloc.string.String.Insts.CoreCloneClone.clone, unit_clone_exact]

theorem primitive_type_exact (value : Prim) :
    ∃ native, Prim.to_type value = Result.ok native ∧
      Represents native (Core038.TypingOperators.primitiveType (primitive value)) := by
  cases value <;> simp [Prim.to_type, primitive, Core038.TypingOperators.primitiveType]
  all_goals constructor

theorem numeric_exact {native : behavior_core.semantic.types.Type} {model : Core038.Values.Ty}
    (relation : Represents native model) :
    behavior_core.semantic.types.Type.is_numeric native =
      Result.ok (Core038.TypingOperators.numeric model) := by
  cases relation <;> simp [behavior_core.semantic.types.Type.is_numeric, Core038.TypingOperators.numeric]

def observeConversion (result : Result Conv) : Result Core038.TypingRules.Conversion := do
  let value ← result
  Result.ok (decodeConversion value)

theorem numeric_conversion_exact {native : behavior_core.semantic.types.Type} {model : Core038.Values.Ty}
    (relation : Represents native model) :
    observeConversion (numeric_conv native) = Result.ok (Core038.TypingOperators.numericConversion model) := by
  have same := equality_reflected relation Represents.integer
  by_cases h : model = .integer <;>
    simp [observeConversion, numeric_conv, Core038.TypingIdentity.type_eq_exact,
    Core038.TypingOperators.numericConversion, same, h, decodeConversion]

theorem primitive_decimal_iff {native : NominalInfo} {model : Core038.Values.NominalDecl}
    (relation : NominalRep native model) : native.underlying = .Decimal ↔ model.underlying = .decimal := by
  constructor
  · intro h
    simpa [h, primitive] using relation.primitive_eq.symm
  · intro h
    apply primitive_injective
    simpa [h, primitive] using relation.primitive_eq

theorem scale_conversion_exact {native : NominalInfo} {model : Core038.Values.NominalDecl}
    {scalar : behavior_core.semantic.types.Type} {modelScalar : Core038.Values.Ty}
    (metadata : NominalRep native model) (relation : Represents scalar modelScalar) :
    observeConversion (scale_conv native scalar) =
      Result.ok (Core038.TypingOperators.scaleConversion model modelScalar) := by
  have primitiveSame := primitive_decimal_iff metadata
  have scalarSame := equality_reflected relation Represents.integer
  by_cases hp : model.underlying = .decimal <;> by_cases hs : modelScalar = .integer <;>
    simp [observeConversion, scale_conv, Core038.TypingIdentity.prim_eq_exact,
    Core038.TypingIdentity.type_eq_exact, primitiveSame, scalarSame,
    Core038.TypingOperators.scaleConversion, hp, hs, decodeConversion]

def observeConversions (result : Result (alloc.vec.Vec Conv)) :
    Result (List Core038.TypingRules.Conversion) := do
  let values ← result
  Result.ok (values.val.map decodeConversion)

theorem promotion_exact {a b : behavior_core.semantic.types.Type} {ma mb : Core038.Values.Ty}
    (ha : Represents a ma) (hb : Represents b mb) :
    observeConversions (promote a b) = Result.ok (Core038.TypingOperators.promotion ma mb) := by
  cases ha <;> cases hb <;>
    simp [observeConversions, promote, numeric_conv, Core038.TypingIdentity.type_eq_exact,
      Core038.TypingOperators.promotion, Core038.TypingOperators.numericConversion,
      decodeConversion, Std.Array.to_slice, Array.make, alloc.slice.Slice.into_vec, lift, alloc.vec.Vec.val]

end Core038.TypingSupport
