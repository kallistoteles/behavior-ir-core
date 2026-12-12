import ExactSelectorProof

namespace Admission240

open Aeneas Aeneas.Std Result ControlFlow
open behavior_core.semantic.types

theorem general_comparison (op : CmpOp) (operands : Slice Operand)
    (noneEngaged : operands.val.any usesExactComparison = false) :
    exact_op_inner (.Cmp op) operands ⦃ output => output = none ⦄ := by
  unfold exact_op_inner
  apply WP.spec_bind (core.slice.SharedSlice.into_iter.spec operands)
  intro it repr
  apply WP.spec_bind (generated_flags_fold it (false, false, false))
  intro flags selected
  obtain ⟨seen, cmp, arith⟩ := flags
  have cmpZero : cmp = false := by
    have equality := congrArg (fun flags : Flags => flags.2.1) selected
    rw [fold_flags, repr.1, repr.2] at equality
    simpa [noneEngaged] using equality
  subst cmp
  change (ok none) ⦃ output => output = none ⦄
  simp only [WP.spec_ok]

theorem general_arithmetic (op : ArithOp) (operands : Slice Operand)
    (noneEngaged : operands.val.any usesExactArithmetic = false) :
    exact_op_inner (.Arith op) operands ⦃ output => output = none ⦄ := by
  unfold exact_op_inner
  apply WP.spec_bind (core.slice.SharedSlice.into_iter.spec operands)
  intro it repr
  apply WP.spec_bind (generated_flags_fold it (false, false, false))
  intro flags selected
  obtain ⟨seen, cmp, arith⟩ := flags
  have arithZero : arith = false := by
    have equality := congrArg (fun flags : Flags => flags.2.2) selected
    rw [fold_flags, repr.1, repr.2] at equality
    simpa [noneEngaged] using equality
  subst arith
  change (ok none) ⦃ output => output = none ⦄
  simp only [WP.spec_ok]

theorem ratio_result : exact_op_inner.ratio = ok (.Exact .Dimensionless) := rfl

theorem nominal_result (n : alloc.sync.Arc NominalInfo) :
    exact_op_inner.exact_of n = ok (.Exact (.Nominal n)) := by
  unfold exact_op_inner.exact_of alloc.sync.Arc.Insts.CoreCloneClone.clone
  erw [Std.bind_ok]

theorem conversions_result :
    exact_op_inner.keep2 ⦃ conversions => conversions.val = [.Keep, .Keep] ⦄ := by
  unfold exact_op_inner.keep2 Std.lift
  erw [Std.bind_ok]
  simp only [WP.spec_ok]
  rfl

#print axioms general_comparison
#print axioms general_arithmetic
#print axioms ratio_result
#print axioms nominal_result
#print axioms conversions_result

end Admission240
