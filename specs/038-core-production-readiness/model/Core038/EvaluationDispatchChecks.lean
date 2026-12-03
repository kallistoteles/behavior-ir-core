import Core038.EvaluationDispatch

namespace Core038.EvaluationDispatch.Checks
set_option autoImplicit false
set_option warningAsError true
open Core038.Values

example (native : behavior_core.semantic.types.Type) (model : Ty)
    (related : Core038.CommandScalar.Represents native model) :
    behavior_core.eval.is_integer native = Aeneas.Std.Result.ok (Core038.Expressions.integerType model) :=
  related_dispatch native model related

example (native : behavior_core.semantic.types.NominalInfo) (model : NominalDecl)
    (metadata : Core038.CommandScalar.NominalRep native model) :
    behavior_core.eval.is_integer (.Nominal ⟨native⟩) = Aeneas.Std.Result.ok (model.underlying == .integer) :=
  nominal_dispatch native model metadata

example (native : behavior_core.semantic.types.Type) :
    ∃ value, behavior_core.eval.is_integer native = Aeneas.Std.Result.ok value :=
  dispatch_total native

end Core038.EvaluationDispatch.Checks
