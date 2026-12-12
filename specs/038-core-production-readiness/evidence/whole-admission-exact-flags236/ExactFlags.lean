import Init

namespace Admission236

/-- Type cases relevant to the three predicates in exact operator selection. -/
inductive OperandShape where
  | exact
  | decimal
  | fixedDecimal
  | decimalNominal
  | other
deriving DecidableEq

structure Flags where
  anyExact : Bool
  comparison : Bool
  arithmetic : Bool
deriving DecidableEq

def exactCase : OperandShape → Bool
  | .exact => true
  | _ => false

def fixedCase : OperandShape → Bool
  | .fixedDecimal => true
  | _ => false

def arithmeticCase : OperandShape → Bool
  | .other => false
  | _ => true

/-- Separate existential scans used by the original classification. -/
def reference (operands : List OperandShape) : Flags :=
  ⟨operands.any exactCase,
    operands.any exactCase || operands.any fixedCase,
    operands.any arithmeticCase⟩

/-- Update only the flags established by one operand. -/
def update (state : Flags) : OperandShape → Flags
  | .exact => ⟨true, true, true⟩
  | .decimal | .decimalNominal => ⟨state.anyExact, state.comparison, true⟩
  | .fixedDecimal => ⟨state.anyExact, true, true⟩
  | .other => state

def union (a b : Flags) : Flags :=
  ⟨a.anyExact || b.anyExact, a.comparison || b.comparison, a.arithmetic || b.arithmetic⟩

theorem fold_from (operands : List OperandShape) (state : Flags) :
    operands.foldl update state = union state (reference operands) := by
  induction operands generalizing state with
  | nil => cases state <;> simp [reference, union]
  | cons first tail ih =>
    rw [List.foldl_cons, ih]
    cases first <;> cases state <;>
      simp [reference, union, update, exactCase, fixedCase, arithmeticCase]

theorem exact_flag_equivalence (operands : List OperandShape) :
    operands.foldl update ⟨false, false, false⟩ = reference operands := by
  rw [fold_from]
  simp [reference, union]

#print axioms exact_flag_equivalence
end Admission236
