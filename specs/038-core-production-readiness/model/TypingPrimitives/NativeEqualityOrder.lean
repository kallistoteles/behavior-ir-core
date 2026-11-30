import Init
set_option warningAsError true
set_option autoImplicit false
namespace Core038.NativeEqualityOrder
/- The native derived NominalInfo comparison tests its primitive operation byte
   first. Only pure, total Boolean results may be permuted by this law. -/
def nativeOrder (name underlying operations scale digest : Bool) : Bool :=
  ((((operations && name) && underlying) && scale) && digest)
def modelOrder (name underlying operations scale digest : Bool) : Bool :=
  ((((name && underlying) && operations) && scale) && digest)
theorem pure_order (name underlying operations scale digest : Bool) :
    nativeOrder name underlying operations scale digest =
      modelOrder name underlying operations scale digest := by
  simp only [nativeOrder, modelOrder, Bool.and_left_comm, Bool.and_comm]

def combine (a b : Except Nat Bool) : Except Nat Bool := do
  let first ← a
  if first then b else pure false

theorem fallible_order_counterexample :
    combine (.error 0) (.error 1) ≠ combine (.error 1) (.error 0) := by
  intro same
  cases same

/- The source Vec loop increments only while index < length. With the native
   representable-length premise this increment cannot overflow its bound. -/
theorem bounded_cursor (index length maximum : Nat)
    (inside : index < length) (representable : length ≤ maximum) : index + 1 ≤ maximum := by
  exact Nat.succ_le_of_lt (Nat.lt_of_lt_of_le inside representable)
end Core038.NativeEqualityOrder
