import Operator245.Funs

namespace Admission246

open Aeneas Aeneas.Std Result
open behavior_core.semantic.types

abbrev Operand := behavior_core.semantic.types.Type

theorem clone_same_value (operand : Operand) :
    behavior_core.semantic.types.Type.Insts.CoreCloneClone.clone operand = ok operand := by
  induction operand with
  | Option inner ih =>
    rw [behavior_core.semantic.types.Type.Insts.CoreCloneClone.clone.eq_def]
    change Std.bind (behavior_core.semantic.types.Type.Insts.CoreCloneClone.clone inner)
      (fun cloned => ok (behavior_core.semantic.types.Type.Option cloned)) = ok (behavior_core.semantic.types.Type.Option inner)
    rw [ih, Std.bind_ok]
  | Exact unit =>
    cases unit <;>
      rw [behavior_core.semantic.types.Type.Insts.CoreCloneClone.clone.eq_def] <;>
      simp [Unit.Insts.CoreCloneClone.clone, alloc.sync.Arc.Insts.CoreCloneClone.clone]
  | _ =>
    simp only [behavior_core.semantic.types.Type.Insts.CoreCloneClone.clone.eq_def,
      alloc.sync.Arc.Insts.CoreCloneClone.clone, alloc.string.String.Insts.CoreCloneClone.clone,
      Std.bind_ok]

def compareOperand : Operand → Operand → Result Bool
  | .BooleanType, .BooleanType
  | .Int, .Int
  | .Decimal, .Decimal
  | .String, .String => ok true
  | .Option left, .Option right => compareOperand left right
  | .Enum left, .Enum right => EnumInfo.Insts.CoreCmpPartialEqEnumInfo.eq left right
  | .Nominal left, .Nominal right => NominalInfo.Insts.CoreCmpPartialEqNominalInfo.eq left right
  | .Exact left, .Exact right => Unit.Insts.CoreCmpPartialEqUnit.eq left right
  | .Id left, .Id right
  | .Entity left, .Entity right => ok (left == right)
  | _, _ => ok false

theorem equality_matches_structure (left right : Operand) :
    behavior_core.semantic.types.Type.Insts.CoreCmpPartialEqType.eq left right =
      compareOperand left right := by
  induction left generalizing right <;> cases right <;>
    rw [behavior_core.semantic.types.Type.Insts.CoreCmpPartialEqType.eq.eq_def] <;>
    first | rfl | apply_assumption

#print axioms clone_same_value
#print axioms equality_matches_structure

end Admission246
