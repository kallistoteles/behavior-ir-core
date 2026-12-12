import ExactBranch

namespace Admission238

theorem checked_branch_result (ratio exact : α → Bool) (flags : Flags) (sig : Signature)
    (operands : List α) (deliver : Selection α → Option β) :
    (branchLocal ratio exact flags sig operands >>= deliver) =
      deliver (original ratio exact flags sig operands) := by
  rw [branch_local_selection]
  rfl

#print axioms checked_branch_result

end Admission238
