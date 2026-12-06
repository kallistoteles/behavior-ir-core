module
public import DecimalScalar115
@[expose] public section
open Aeneas Aeneas.Std Result

namespace DecimalSourceRules115
open DecimalScalar115

/-- Faithful pre-decoder rules: the original counts UTF-8 bytes after trim,
    and separately counts the UTF-8 bytes in the optional fractional part. -/
def sourceGate (cs : List Char) : Prop :=
  let (whole, fraction) := partsChars (unsignedChars cs)
  CharGroup whole ∧ CharTail fraction ∧
    (encoding ((whole ++ fraction.getD []).dropWhile (fun c => c.toNat == 48))).length ≤ 28 ∧
    (encoding (fraction.getD [])).length ≤ 28

private theorem digits_append (xs ys : List Char) (hx : CharDigits xs) (hy : CharDigits ys) :
    CharDigits (xs ++ ys) := by
  intro c hc
  rcases List.mem_append.mp hc with h | h
  · exact hx c h
  · exact hy c h

private theorem count_trimmed (cs : List Char) (hd : CharDigits cs) :
    (encoding (cs.dropWhile (fun c => c.toNat == 48))).length =
      (cs.dropWhile (fun c => c.toNat == 48)).length := by
  apply length_encoding_digits
  intro c hc
  exact hd c ((List.dropWhile_sublist _).subset hc)

theorem charGate_exact (cs : List Char) : charGate cs ↔ sourceGate cs := by
  unfold charGate sourceGate
  cases h : partsChars (unsignedChars cs) with
  | mk whole fraction =>
    cases fraction with
    | none =>
      simp only [Option.getD_none, List.append_nil, List.length_nil, CharTail,
        true_and, Nat.zero_le, and_true]
      constructor
      · intro ⟨hg, hw⟩
        have hLen : (encoding []).length ≤ 28 := by decide
        exact ⟨hg, (count_trimmed whole hg.2).symm ▸ hw, hLen⟩
      · intro ⟨hg, hw, _⟩
        exact ⟨hg, (count_trimmed whole hg.2) ▸ hw⟩
    | some frac =>
      simp only [Option.getD_some, CharTail]
      constructor
      · intro ⟨hg, hh, hw, hf⟩
        exact ⟨hg, hh, (count_trimmed _ (digits_append whole frac hg.2 hh.2)).symm ▸ hw,
          (length_encoding_digits _ hh.2).symm ▸ hf⟩
      · intro ⟨hg, hh, hw, hf⟩
        exact ⟨hg, hh, (count_trimmed _ (digits_append whole frac hg.2 hh.2)) ▸ hw,
          (length_encoding_digits _ hh.2) ▸ hf⟩

theorem generated_lexical_success (text : Str) (cs : List Char) (h : text.val = encoding cs) :
    decimal_text_gate.accepts_decimal_text text = ok true ↔ sourceGate cs :=
  (generated_text_scalar text cs h).trans (charGate_exact cs)

theorem generated_lexical_rejection (text : Str) (cs : List Char) (h : text.val = encoding cs) :
    decimal_text_gate.accepts_decimal_text text = ok false ↔ ¬ sourceGate cs := by
  rw [← generated_lexical_success text cs h, DecimalStep114.text_exact]
  cases DecimalStep114.accepts text.val <;> simp

end DecimalSourceRules115
