import Projection255.Funs

namespace Admission255

open Aeneas Aeneas.Std Result
open behavior_core.admit.hash

abbrev Bytes := List U8
abbrev Encoder := Enc

def fits (initial suffix : Bytes) : Prop :=
  initial.length + suffix.length ≤ Usize.max

def canonicalCount (n : Nat) : U32 :=
  U32.ofNatCore (min n U32.max) (by
    have leMax := Nat.min_le_right n U32.max
    rw [U32.max_eq] at leMax
    simp only [U32.max_eq, UScalarTy.U32_numBits_eq]
    omega)

def countBytes (n : Nat) : Bytes := (core.num.U32.to_be_bytes (canonicalCount n)).val

def textBytes (s : Str) : Bytes := countBytes s.val.length ++ s.val

private theorem extend_bytes (enc : Encoder) (add : Slice U8) (room : fits enc.val add.val) :
    alloc.vec.Vec.extend_from_slice core.clone.CloneU8 enc add
      ⦃ next => next.val = enc.val ++ add.val ⦄ := by
  unfold alloc.vec.Vec.extend_from_slice
  have valid : enc.length + add.length ≤ Usize.max := room
  simp only [dite_eq_left valid]
  apply WP.spec_bind (List.clone_spec (by intros; rfl))
  intro cloned outcome
  simp only [WP.spec_ok, alloc.vec.Vec.from_val, outcome.1]

theorem append_tag (enc : Encoder) (tag : U8) (room : fits enc.val [tag]) :
    Enc.u8 enc tag ⦃ pair => pair.1.val = enc.val ++ [tag] ∧ pair.2 = id ⦄ := by
  have space : enc.val.length < Usize.max := by unfold fits at room; simp at room; omega
  unfold Enc.u8
  apply WP.spec_bind (alloc.vec.Vec.push_spec enc tag space)
  intro result observed
  exact (WP.spec_ok (result, id)).mpr ⟨observed, rfl⟩

private theorem saturated_count (n : Usize) :
    core.convert.num.ptr_try_from_impls.TryFromU32Usize.try_from n
      ⦃ raw => core.result.Result.unwrap_or raw core.num.U32.MAX = canonicalCount n.val ⦄ := by
  apply WP.spec_mono (core.convert.num.ptr_try_from_impls.TryFromU32Usize.try_from.step_spec n)
  intro result outcomes
  by_cases bound : n.val ≤ U32.max
  · obtain ⟨word, equal, value⟩ := outcomes.1 bound
    rw [equal]
    apply UScalar.eq_of_val_eq
    simpa [canonicalCount, core.result.Result.unwrap_or, Nat.min_eq_left bound] using value
  · have equal := outcomes.2 (Nat.lt_of_not_ge bound)
    rw [equal]
    apply UScalar.eq_of_val_eq
    have below : 4294967295 ≤ n.val := by
      simpa only [U32.max_eq] using Nat.le_of_lt (Nat.lt_of_not_ge bound)
    simp [canonicalCount, core.result.Result.unwrap_or, U32.rMax, U32.max_eq, below]

theorem append_count (enc : Encoder) (n : Usize) (room : fits enc.val (countBytes n.val)) :
    Enc.u32 enc n ⦃ pair => pair.1.val = enc.val ++ countBytes n.val ∧ pair.2 = id ⦄ := by
  unfold Enc.u32
  apply WP.spec_bind (saturated_count n)
  intro raw value
  simp only [Std.lift, value, Std.bind_ok]
  let bytes := Array.to_slice (core.num.U32.to_be_bytes (canonicalCount n.val))
  have roomSlice : fits enc.val bytes.val := by simpa only [bytes, Array.val_to_slice, countBytes] using room
  apply WP.spec_bind (extend_bytes enc bytes roomSlice)
  intro result observed
  exact (WP.spec_ok (result, id)).mpr ⟨by simpa only [bytes, Array.val_to_slice, countBytes] using observed, rfl⟩

theorem append_digest (enc : Encoder) (hash : Array U8 32#usize) (room : fits enc.val hash.val) :
    Enc.href enc hash ⦃ pair => pair.1.val = enc.val ++ hash.val ∧ pair.2 = id ⦄ := by
  unfold Enc.href
  simp only [Std.lift, Std.bind_ok]
  have roomSlice : fits enc.val hash.to_slice.val := by simpa only [Array.val_to_slice] using room
  apply WP.spec_bind (extend_bytes enc (Array.to_slice hash) roomSlice)
  intro result observed
  exact (WP.spec_ok (result, id)).mpr ⟨by simpa only [Array.val_to_slice] using observed, rfl⟩

theorem append_text (enc : Encoder) (text : Str) (room : fits enc.val (textBytes text)) :
    Enc.str enc text ⦃ pair => pair.1.val = enc.val ++ textBytes text ∧ pair.2 = id ⦄ := by
  have partialFits : fits enc.val (countBytes text.val.length) := by
    unfold fits textBytes at room
    unfold fits
    simp only [List.length_append] at room
    omega
  unfold Enc.str
  simp only [core.str.Str.len, Std.bind_ok]
  apply WP.spec_bind (append_count enc text.len partialFits)
  intro ⟨initial, back⟩ stored
  have prefixBytes : initial.val = enc.val ++ countBytes text.val.length := stored.1
  have restore : back = id := stored.2
  subst back
  have remaining : fits initial.val text.val := by
    simpa [fits, prefixBytes, textBytes, List.length_append, Nat.add_assoc] using room
  change (do
    let raw ← core.str.Str.as_bytes text
    let result ← alloc.vec.Vec.extend_from_slice core.clone.CloneU8 initial raw
    ok (result, id)) ⦃ pair => pair.1.val = enc.val ++ textBytes text ∧ pair.2 = id ⦄
  unfold core.str.Str.as_bytes
  erw [Std.bind_ok]
  apply WP.spec_bind (extend_bytes initial text remaining)
  intro result observed
  refine (WP.spec_ok (result, id)).mpr ⟨?_, rfl⟩
  rw [observed, prefixBytes, List.append_assoc]
  rfl

#print axioms append_tag
#print axioms append_count
#print axioms append_digest
#print axioms append_text

end Admission255
