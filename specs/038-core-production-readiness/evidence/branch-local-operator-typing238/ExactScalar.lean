import ExactBranch

namespace Admission238

theorem scalar_integer_matches_disjunction (aNum bNum aInt bInt : Bool)
    (aClassification : aInt = true → aNum = true)
    (bClassification : bInt = true → bNum = true)
    (oneNumeric : aNum ≠ bNum) :
    (if aNum then aInt else bInt) = (aInt || bInt) := by
  cases aNum <;> cases bNum <;> cases aInt <;> cases bInt <;> simp_all

#print axioms scalar_integer_matches_disjunction

end Admission238
