import FractionBoundary
import FractionExpected

open Aeneas Aeneas.Std Result

namespace Admission234

/-- The nonnegative numeral represented by an ASCII decimal digit sequence. -/
def digitsValue (bytes : List U8) : Nat :=
  bytes.foldl (fun value byte => 10 * value + (byte.val - 48)) 0

private theorem append_zeroes (suffix : List U8) (value : Nat)
    (zero : ∀ j, j < suffix.length → suffix[j]? = some 48#u8) :
    suffix.foldl (fun v byte => 10 * v + (byte.val - 48)) value =
      value * 10 ^ suffix.length := by
  induction suffix generalizing value with
  | nil => simp
  | cons first tail ih =>
    have firstZero : first = 48#u8 := by simpa using zero 0 (by simp)
    have tailZero (j : Nat) (inside : j < tail.length) : tail[j]? = some 48#u8 := by
      simpa using zero (j + 1) (by simp; omega)
    subst first
    have digit : (48#u8).val = 48 := by simp
    simp only [List.foldl_cons, List.length_cons, digit, Nat.sub_self, Nat.add_zero]
    rw [ih (10 * value) tailZero, Nat.pow_succ]
    ac_rfl

theorem suffix_value (bytes : List U8) (offset : Nat)
    (suffix : Admission233.ZeroSuffix bytes offset) :
    digitsValue bytes = digitsValue (bytes.take offset) * 10 ^ (bytes.length - offset) := by
  have removeZero (j : Nat) (inside : j < (bytes.drop offset).length) :
      (bytes.drop offset)[j]? = some 48#u8 := by
    rw [List.getElem?_drop]
    exact suffix (offset + j) (by omega) (by simp at inside; omega)
  conv_lhs =>
    rw [← List.take_append_drop offset bytes]
  unfold digitsValue
  rw [List.foldl_append, append_zeroes _ _ removeZero, List.length_drop]

/-- The ordinary scaled value is preserved by cutting at the actual generated offset. -/
theorem generated_preserves_value (text : Str) :
    behavior_core.exact.fraction_end text ⦃ offset =>
      digitsValue text.val * 10 ^ offset.val =
        digitsValue (text.val.take offset.val) * 10 ^ text.val.length ⦄ := by
  apply WP.spec_mono (Admission233.fraction_end_with_library text)
  intro offset result
  have inside := result.1
  have partition : offset.val + (text.val.length - offset.val) = text.val.length := by omega
  have power : (10 : Nat)^text.val.length = 10^offset.val * 10^(text.val.length - offset.val) := by
    rw [← Nat.pow_add, partition]
  rw [suffix_value _ _ result.2.1, power]
  ac_rfl

/-- A padded decimal numeral permits any checked split offset. -/
def DecimalBytes (text : Str) : Prop :=
  ∀ j, j < text.val.length → ∃ byte : U8,
    text.val[j]? = some byte ∧ 48 ≤ byte.val ∧ byte.val ≤ 57

theorem checked_first_split (text : Str) (offset : Usize)
    (digits : DecimalBytes text) (inside : offset.val ≤ text.val.length) :
    native104probe.boundary text offset = ok true := by
  rw [NativeStd105.boundary_exact]
  unfold AsciiHelpers101.boundary
  by_cases endpoint : offset.val = 0 ∨ offset.val = text.val.length
  · simp [endpoint]
  · have unequal : offset.val ≠ text.val.length := fun eq => endpoint (Or.inr eq)
    obtain ⟨byte, lookup, low, high⟩ := digits offset.val (by omega)
    have ascii : byte.val < 128 := by omega
    simp [endpoint, lookup, ascii]

/-- The first cut at length minus scale is accepted for padded decimal bytes. -/
theorem first_split_at_scale (text : Str) (scale : Usize)
    (digits : DecimalBytes text) (width : scale.val < text.val.length) :
    (do
      let cut ← Slice.len text - scale
      native104probe.boundary text cut) = ok true := by
  have length : (Slice.len text).val = text.val.length := by scalar_tac
  have subBound : scale.val ≤ (Slice.len text).val := by omega
  apply AsciiHelpers101.eq_ok_of_spec
  apply WP.spec_bind (Usize.sub_spec subBound)
  intro cut computed
  have offset := computed.1
  rw [checked_first_split text cut digits (by omega)]
  exact (WP.spec_ok true).mpr rfl

#print axioms suffix_value
#print axioms generated_preserves_value
#print axioms first_split_at_scale
end Admission234
