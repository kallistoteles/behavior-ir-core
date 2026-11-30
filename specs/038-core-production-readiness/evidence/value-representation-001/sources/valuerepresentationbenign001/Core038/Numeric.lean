import Init.Data.Rat
import Std.Tactic

/- Independent mathematical numeric operations. No native Rust functions,
   generated translation or assumed native-equivalence theorem occurs here. -/
namespace Core038

set_option maxRecDepth 4096
set_option exponentiation.threshold 1024
set_option warningAsError true

deriving instance DecidableEq for Except

inductive NumericError where
  | overflow | divisionByZero | invalid | exactBound | notRepresentable
  deriving DecidableEq, Repr

inductive Rounding where
  | halfEven | halfUp | down | up | floor | ceiling
  deriving DecidableEq, Repr

def intMin : Int := -(2 ^ 63)
def intMax : Int := 2 ^ 63 - 1
def IntValid (n : Int) : Prop := intMin ≤ n ∧ n ≤ intMax
instance (n : Int) : Decidable (IntValid n) := inferInstanceAs (Decidable (_ ∧ _))

def checkedInt (n : Int) : Except NumericError Int :=
  if IntValid n then .ok n else .error .overflow

def intAdd (a b : Int) : Except NumericError Int := checkedInt (a + b)
def intSub (a b : Int) : Except NumericError Int := checkedInt (a - b)
def intMul (a b : Int) : Except NumericError Int := checkedInt (a * b)

-- Rat is reduced with a positive denominator; native BigRational needs its
-- own representation relation. MAX_BITS=511 is the actual current limit.
def ExactValid (q : Rat) : Prop := q.num.natAbs < 2 ^ 511 ∧ q.den < 2 ^ 511
instance (q : Rat) : Decidable (ExactValid q) := inferInstanceAs (Decidable (_ ∧ _))
def checkedExact (q : Rat) : Except NumericError Rat :=
  if ExactValid q then .ok q else .error .exactBound
def exactAdd (a b : Rat) : Except NumericError Rat := checkedExact (a + b)
def exactSub (a b : Rat) : Except NumericError Rat := checkedExact (a - b)
def exactMul (a b : Rat) : Except NumericError Rat := checkedExact (a * b)
def exactDiv (a b : Rat) : Except NumericError Rat :=
  if b.num = 0 then .error .divisionByZero else checkedExact (a / b)

def DecimalValid (q : Rat) : Prop :=
  ∃ coefficient : Int, ∃ scale : Nat,
    scale ≤ 28 ∧ coefficient.natAbs < 10 ^ 28 ∧ q = mkRat coefficient (10 ^ scale)

def FixedValid (scale : Nat) (q : Rat) : Prop :=
  scale ≤ 28 ∧ ∃ coefficient : Int,
    coefficient.natAbs < 10 ^ 28 ∧ q = mkRat coefficient (10 ^ scale)

-- Euclidean division by positive denominator gives the mathematical floor.
-- Rounding is defined from that floor and the nonnegative remainder, not from
-- a host floating point number or a rounded intermediate.
def roundInteger (mode : Rounding) (q : Rat) : Int :=
  let lower := q.num / (q.den : Int)
  let remainder := q.num % (q.den : Int)
  if remainder = 0 then lower else
    let upper := lower + 1
    match mode with
    | .floor => lower
    | .ceiling => upper
    | .down => if q.num < 0 then upper else lower
    | .up => if q.num < 0 then lower else upper
    | .halfUp | .halfEven =>
      if 2 * remainder < (q.den : Int) then lower
      else if (q.den : Int) < 2 * remainder then upper
      else if mode = .halfUp then (if q.num < 0 then lower else upper)
      else if lower % 2 = 0 then lower else upper

def rescale (mode : Rounding) (scale : Nat) (q : Rat) : Except NumericError Rat :=
  let coefficient := roundInteger mode (q * ((10 ^ scale : Nat) : Rat))
  if scale ≤ 28 ∧ coefficient.natAbs < 10 ^ 28 then
    .ok (mkRat coefficient (10 ^ scale))
  else .error .overflow

-- This deliberately sequences every check. Cancellation at the end cannot
-- justify reordering an intermediate native overflow.
def intSumFrom (acc : Int) : List Int → Except NumericError Int
  | [] => .ok acc
  | x :: xs => do
      let next ← intAdd acc x
      intSumFrom next xs
def intSum (xs : List Int) : Except NumericError Int := intSumFrom 0 xs

theorem checkedInt_sound (n value : Int) (h : checkedInt n = .ok value) :
    value = n ∧ IntValid value := by
  simp only [checkedInt] at h
  split at h <;> simp_all

theorem checkedInt_error_iff (n : Int) :
    checkedInt n = .error .overflow ↔ ¬ IntValid n := by
  simp [checkedInt]

theorem checkedExact_sound (q value : Rat) (h : checkedExact q = .ok value) :
    value = q ∧ ExactValid value := by
  simp only [checkedExact] at h
  split at h <;> simp_all

theorem exactDiv_zero (a : Rat) : exactDiv a 0 = .error .divisionByZero := by
  simp [exactDiv]

theorem intSumFrom_first_error (acc x : Int) (xs : List Int)
    (h : ¬ IntValid (acc + x)) :
    intSumFrom acc (x :: xs) = .error .overflow := by
  simp only [intSumFrom, intAdd, checkedInt, ite_eq_right h]
  rfl

theorem rescale_sound (mode : Rounding) (scale : Nat) (q value : Rat)
    (h : rescale mode scale q = .ok value) : FixedValid scale value := by
  simp only [rescale] at h
  split at h
  next bounds =>
    cases h
    exact ⟨bounds.1, _, bounds.2, rfl⟩
  next => cases h

theorem checkedInt_i64_bounds (n value : Int) (h : checkedInt n = .ok value) :
    -(2 ^ 63) ≤ value ∧ value ≤ 2 ^ 63 - 1 := by
  exact (checkedInt_sound n value h).2

theorem checkedInt_complete (n : Int) (h : -(2 ^ 63) ≤ n ∧ n ≤ 2 ^ 63 - 1) :
    checkedInt n = .ok n := by
  have valid : IntValid n := h
  simp [checkedInt, valid]

theorem checkedExact_511_bounds (q value : Rat) (h : checkedExact q = .ok value) :
    value.num.natAbs < 2 ^ 511 ∧ value.den < 2 ^ 511 := by
  exact (checkedExact_sound q value h).2

theorem checkedExact_complete (q : Rat)
    (h : q.num.natAbs < 2 ^ 511 ∧ q.den < 2 ^ 511) : checkedExact q = .ok q := by
  have valid : ExactValid q := h
  simp [checkedExact, valid]

theorem exactDiv_nonzero (a b : Rat) (h : b.num ≠ 0) :
    exactDiv a b = checkedExact (a / b) := by
  simp [exactDiv, h]

theorem roundInteger_integral (mode : Rounding) (n : Int) :
    roundInteger mode (n : Rat) = n := by
  simp [roundInteger]

theorem rescale_exact (mode : Rounding) (scale : Nat) (q value : Rat)
    (h : rescale mode scale q = .ok value) :
    value = mkRat (roundInteger mode (q * ((10 ^ scale : Nat) : Rat))) (10 ^ scale) := by
  simp only [rescale] at h
  split at h <;> simp_all

-- Closed discriminating cases are kernel reductions, not native_decide.
theorem integer_add_overflow : intAdd intMax 1 = .error .overflow := by decide
theorem integer_sub_overflow : intSub intMin 1 = .error .overflow := by decide
theorem integer_sum_intermediate_overflow : intSum [intMax, 1, -1] = .error .overflow := by decide
theorem round_half_even_positive : roundInteger .halfEven (mkRat 5 2) = 2 := by decide
theorem round_half_even_negative : roundInteger .halfEven (mkRat (-5) 2) = -2 := by decide
theorem round_half_up_negative : roundInteger .halfUp (mkRat (-5) 2) = -3 := by decide
theorem round_down_negative : roundInteger .down (mkRat (-121) 100) = -1 := by decide
theorem round_up_negative : roundInteger .up (mkRat (-121) 100) = -2 := by decide
theorem round_floor_negative : roundInteger .floor (mkRat (-121) 100) = -2 := by decide
theorem round_ceiling_negative : roundInteger .ceiling (mkRat (-121) 100) = -1 := by decide
theorem rescale_eighth_half_even : rescale .halfEven 2 (mkRat 1 8) = .ok (mkRat 3 25) := by
  unfold rescale
  rw [Rat.mul_def']
  decide
theorem division_zero_regression : exactDiv 1 0 = .error .divisionByZero := by decide
theorem exact_511_bound_regression : checkedExact (mkRat (2 ^ 511) 1) = .error .exactBound := by decide

end Core038
