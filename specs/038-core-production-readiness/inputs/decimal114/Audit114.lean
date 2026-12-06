module
public import DecimalStep114
@[expose] public section
open Aeneas Aeneas.Std Result
open decimal_text_gate

example (s : Scan) (x : U8)
    (hs : s.significant.val ≤ 28) (hf : s.fractional.val ≤ 28) :
    ∃ r : Option Scan, Scan.advance s x = ok r ∧
      r.map DecimalStep114.State.ofScan =
        DecimalStep114.advance (DecimalStep114.State.ofScan s) x.val :=
  DecimalStep114.advance_exact s x hs hf

example (bytes : Slice U8) (xs : List U8) (i : Usize) (s : Scan)
    (hxs : bytes.val.drop i.val = xs)
    (hs : s.significant.val ≤ 28) (hf : s.fractional.val ≤ 28) :
    accepts_decimal_bytes_loop bytes i s =
      ok (DecimalStep114.scan (DecimalStep114.State.ofScan s) xs) :=
  DecimalStep114.loop_exact bytes xs i s hxs hs hf

example (bytes : Slice U8) :
    accepts_decimal_bytes bytes = ok (DecimalStep114.accepts bytes.val) :=
  DecimalStep114.bytes_exact bytes

example (s : Str) :
    accepts_decimal_text s = ok (DecimalStep114.accepts s.val) :=
  DecimalStep114.text_exact s

#print axioms DecimalStep114.advance_exact
#print axioms DecimalStep114.loop_exact
#print axioms DecimalStep114.bytes_exact
#print axioms DecimalStep114.text_exact
