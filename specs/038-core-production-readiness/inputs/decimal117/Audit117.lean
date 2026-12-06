module
public import DecimalMagnitude117
public import DecimalCoefficientModel117
@[expose] public section
open Aeneas Aeneas.Std Result

example (ds : List Nat) (hd : DecimalMagnitude117.AllDigits ds) (k : Nat) :
    DecimalMagnitude117.accumulate 0 ds < 10^k ↔ (ds.dropWhile (· == 0)).length ≤ k :=
  DecimalMagnitude117.magnitude_limit ds hd k

example (m scale : Nat) (hm : m < 10^28) (hs : scale ≤ 28) : m < 2^96 ∧ scale ≤ 28 :=
  DecimalMagnitude117.accepted_constructor_range m scale hm hs

example (s : Str) :
    ∃ r, decimal_coefficient.parse_coefficient s = ok r ∧
      r.map DecimalCoefficientModel117.partsView = DecimalCoefficientModel117.parseModel s.val :=
  DecimalCoefficientModel117.text_exact s

#print axioms DecimalMagnitude117.magnitude_limit
#print axioms DecimalMagnitude117.accepted_constructor_range
#print axioms DecimalCoefficientModel117.text_exact
