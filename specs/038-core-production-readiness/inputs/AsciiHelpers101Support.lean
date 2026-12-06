module
public import BehaviorCore.Funs
@[expose] public section
open Aeneas Aeneas.Std Result Error
namespace AsciiHelpers101

/-- Total correctness for this effect excludes both failure and divergence. -/
theorem eq_ok_of_spec {α : Type _} (m : Result α) (r : α)
    (h : WP.spec m (fun x => x = r)) : m = ok r := by
  cases m using Result.cases with
  | ret x =>
    exact congrArg Result.ok ((WP.spec_ok x).mp h)
  | vis e k => exact False.elim ((WP.spec_vis e k).mp h)
  | div => exact False.elim (WP.spec_div.mp h)

/-- Derive the exact checked result from the public usize specification;
    no access to the nonexposed addition body is needed. -/
theorem add_exact (x y z : Usize) (hbound : x.val + y.val ≤ Usize.max)
    (hvalue : z.val = x.val + y.val) : x + y = ok z := by
  apply eq_ok_of_spec
  apply WP.spec_mono (Usize.add_spec hbound)
  intro w hw
  exact UScalar.eq_of_val_eq (hw.trans hvalue.symm)

end AsciiHelpers101
