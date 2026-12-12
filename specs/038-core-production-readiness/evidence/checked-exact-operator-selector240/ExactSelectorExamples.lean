import ExactSelectorExpected

namespace Admission240

open Aeneas Aeneas.Std Result ControlFlow
open behavior_core.semantic.types

theorem two_decimals_add (operands : Slice Operand)
    (operandsExact : operands.val = [.Decimal, .Decimal]) :
    exact_op_inner (.Arith .Add) operands
      ⦃ output => ∃ conversions : alloc.vec.Vec Conv,
        output = some (.Ok (.Exact .Dimensionless, conversions)) ∧
        conversions.val = [.Keep, .Keep] ⦄ := by
  unfold exact_op_inner
  apply WP.spec_bind (core.slice.SharedSlice.into_iter.spec operands)
  intro it repr
  apply WP.spec_bind (generated_flags_fold it (false, false, false))
  intro flags selected
  obtain ⟨seen, cmp, arith⟩ := flags
  have arithOne : arith = true := by
    have equality := congrArg (fun flags : Flags => flags.2.2) selected
    rw [fold_flags, repr.1, repr.2, operandsExact] at equality
    simpa [usesExactArithmetic] using equality
  subst arith
  have two : operands.len.val = 2 := by
    change operands.val.length = 2
    simp [operandsExact]
  have first : Slice.index_usize operands 0#usize = ok .Decimal := by
    simp [Slice.index_usize, operandsExact]
  have second : Slice.index_usize operands 1#usize = ok .Decimal := by
    simp [Slice.index_usize, operandsExact]
  simp only [two, first, second, Std.bind_ok, kind, ratio_result]
  apply WP.spec_bind conversions_result
  intro conversions actual
  simp only [WP.spec_ok]
  exact ⟨conversions, rfl, actual⟩

#print axioms two_decimals_add

end Admission240
