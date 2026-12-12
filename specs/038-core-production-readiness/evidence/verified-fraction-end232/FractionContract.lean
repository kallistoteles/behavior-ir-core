import Aeneas

open Aeneas Aeneas.Std

namespace Admission232

/-- All bytes at or after the proposed end are ASCII zeroes. -/
def ZeroSuffix (bytes : List U8) (stop : Nat) : Prop :=
  ∀ offset, stop ≤ offset → offset < bytes.length → bytes[offset]? = some 48#u8

/-- The offset lies just after the last nonzero byte, or is zero for an all-zero list. -/
def FractionEnd (bytes : List U8) (stop : Nat) : Prop :=
  stop ≤ bytes.length ∧ ZeroSuffix bytes stop ∧
    (0 < stop → bytes[stop - 1]? ≠ some 48#u8)

theorem FractionEnd.unique {bytes : List U8} {left right : Nat}
    (hl : FractionEnd bytes left) (hr : FractionEnd bytes right) : left = right := by
  have notLess (a b : Nat) (ha : FractionEnd bytes a) (hb : FractionEnd bytes b) : ¬ a < b := by
    intro less
    have positive : 0 < b := by omega
    have inside : b - 1 < bytes.length := by have := hb.1; omega
    exact hb.2.2 positive (ha.2.1 (b - 1) (by omega) inside)
  exact Nat.le_antisymm (Nat.le_of_not_gt (notLess right left hr hl))
    (Nat.le_of_not_gt (notLess left right hl hr))

end Admission232
