import ExactFlags

namespace Admission236

/-- Each cumulative flag agrees with its independently stated existential test. -/
theorem checked_flags (operands : List OperandShape) :
    let actual := operands.foldl update ⟨false, false, false⟩
    actual.anyExact = operands.any exactCase ∧
    actual.comparison = (operands.any exactCase || operands.any fixedCase) ∧
    actual.arithmetic = operands.any arithmeticCase := by
  dsimp
  rw [exact_flag_equivalence]
  exact ⟨rfl, rfl, rfl⟩

#print axioms checked_flags
end Admission236
