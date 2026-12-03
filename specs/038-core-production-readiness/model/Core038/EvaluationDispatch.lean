import Core038.CommandScalar
import Core038.Expressions

/- Actual extracted dispatch, complete data-level type relation. Native heap,
   compiler/cfg and the complete evaluator remain explicit open boundaries. -/
namespace Core038.EvaluationDispatch
set_option autoImplicit false
set_option warningAsError true
open Core038.Values

def nativeInteger : behavior_core.semantic.types.Type → Bool
  | .Int => true
  | .Nominal n => Core038.CommandScalar.primitive n.value.underlying == .integer
  | _ => false

theorem primitive_integer_test (p : behavior_core.semantic.types.Prim) :
    behavior_core.semantic.types.Prim.Insts.CoreCmpPartialEqPrim.eq p .Int =
      Aeneas.Std.Result.ok (Core038.CommandScalar.primitive p == Primitive.integer) := by
  cases p <;> simp [behavior_core.semantic.types.Prim.Insts.CoreCmpPartialEqPrim.eq,
    Core038.CommandScalar.primitive,
    behavior_core.semantic.types.Prim.read_discriminant]

theorem native_dispatch (native : behavior_core.semantic.types.Type) :
    behavior_core.eval.is_integer native = Aeneas.Std.Result.ok (nativeInteger native) := by
  cases native with
  | Nominal n =>
      simp [behavior_core.eval.is_integer, alloc.sync.Arc.Insts.CoreOpsDerefDeref.deref,
        nativeInteger, primitive_integer_test]
  | _ => rfl

theorem related_dispatch (native : behavior_core.semantic.types.Type) (model : Ty)
    (related : Core038.CommandScalar.Represents native model) :
    behavior_core.eval.is_integer native = Aeneas.Std.Result.ok (Core038.Expressions.integerType model) := by
  rw [native_dispatch]
  cases related with
  | nominal metadata =>
      simp only [nativeInteger, Core038.Expressions.integerType]
      rw [metadata.primitive_eq]
  | _ => rfl

theorem nominal_dispatch (native : behavior_core.semantic.types.NominalInfo) (model : NominalDecl)
    (metadata : Core038.CommandScalar.NominalRep native model) :
    behavior_core.eval.is_integer (.Nominal ⟨native⟩) = Aeneas.Std.Result.ok (model.underlying == .integer) := by
  exact related_dispatch (.Nominal ⟨native⟩) (.nominal model) (.nominal metadata)

theorem dispatch_total (native : behavior_core.semantic.types.Type) :
    ∃ value, behavior_core.eval.is_integer native = Aeneas.Std.Result.ok value :=
  ⟨nativeInteger native, native_dispatch native⟩

theorem optional_not_integer (inner : behavior_core.semantic.types.Type) :
    behavior_core.eval.is_integer (.Option inner) = Aeneas.Std.Result.ok false := rfl

theorem exact_not_integer (unit : behavior_core.semantic.types.Unit) :
    behavior_core.eval.is_integer (.Exact unit) = Aeneas.Std.Result.ok false := rfl

theorem integer_is_integer : behavior_core.eval.is_integer .Int = Aeneas.Std.Result.ok true := rfl

theorem boolean_not_integer : behavior_core.eval.is_integer .Bool = Aeneas.Std.Result.ok false := rfl

end Core038.EvaluationDispatch
