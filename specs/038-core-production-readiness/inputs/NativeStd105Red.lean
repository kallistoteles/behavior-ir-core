module
public import BehaviorCore.Funs
public import AsciiHelpers101Support
@[expose] public section
open Aeneas Aeneas.Std Result Error

namespace NativeStd105

/-- Exact data result of the actual generated standard-library body. -/
theorem as_bytes_exact (s : Str) :
    native104probe.core.str.Str.as_bytes s = ok s := by
  rfl

theorem byte_view_exact (s : Str) :
    native104probe.byte_view s = ok s := by
  rfl

/-- Conditional on the explicit, existing concrete first-read model.
    Native source correspondence for that external function remains open. -/
theorem first_model_exact (s : Str) :
    native104probe.first s = ok s.val.head? := by
  rfl

/-- Complete result equality includes absence of failure and divergence.
    The independent byte-boundary predicate predates this extraction. -/
theorem boundary_exact (s : Str) (i : Usize) :
    native104probe.boundary s i = ok (AsciiHelpers101.boundary s i.val) := by
  rfl

end NativeStd105
