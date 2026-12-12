import IndexedScan

namespace Admission241

theorem scans_from_start (test : α → Bool) (operands : List α) :
    cursorAny test operands 0 = operands.any test ∧
    Bool.not (cursorAny (fun operand => Bool.not (test operand)) operands 0) = operands.all test := by
  constructor
  · simpa using cursor_any test operands 0
  · simpa using cursor_all test operands 0

#print axioms scans_from_start

end Admission241
