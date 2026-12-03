import Core038.CommandConstruction
import Core038.CommandScalar

namespace Core038.CommandConstructionScalar
set_option warningAsError true
set_option autoImplicit false

theorem classifiers_agree (ty : Core038.Values.Ty) :
    Core038.CommandScalar.supported ty = Core038.CommandConstruction.payloadScalar ty := by
  induction ty <;> simp_all [Core038.CommandScalar.supported, Core038.CommandConstruction.payloadScalar]

theorem native_payload_classification (native : Core038.CommandScalar.NativeTy) (model : Core038.Values.Ty)
    (related : Core038.CommandScalar.Represents native model) :
    behavior_core.commands.supported_scalar native =
      Aeneas.Std.Result.ok (Core038.CommandConstruction.payloadScalar model) := by
  rw [← classifiers_agree]
  exact Core038.CommandScalar.related_classification native model related

end Core038.CommandConstructionScalar
