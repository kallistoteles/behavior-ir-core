module
public import Utf8HelperSpec103
public import AsciiHelpers102
@[expose] public section
open Aeneas Aeneas.Std Result Error
namespace Utf8Helpers103Support
open Utf8HelperSpec103

@[simp] theorem byte_eq_iff (a b : UInt8) : byte a = byte b ↔ a = b := by
  constructor
  · intro h
    apply UInt8.toBitVec_inj.mp
    exact congrArg (fun x : U8 => x.bv) h
  · intro h; exact congrArg byte h

theorem first_byte_boundary : FirstByteBoundary := by
  intro b hb
  change b.toNat < 128 ∨ 192 ≤ b.toNat
  by_contra hn
  have hc : b.isUTF8ContinuationByte := by
    apply UInt8.isUTF8ContinuationByte_iff_le_and_lt.mpr
    constructor
    · change 128 ≤ b.toNat; omega
    · change b.toNat < 192; omega
  have hm := UInt8.isUTF8ContinuationByte_iff.mp hc
  rcases hb with ha | ha | ha | ha
  · have h₁ := congrArg (fun x : UInt8 => x.toBitVec.getLsbD 7) ha
    have h₂ := congrArg (fun x : UInt8 => x.toBitVec.getLsbD 7) hm
    simp at h₁ h₂
    simp_all
  · have h₁ := congrArg (fun x : UInt8 => x.toBitVec.getLsbD 6) ha
    have h₂ := congrArg (fun x : UInt8 => x.toBitVec.getLsbD 6) hm
    simp at h₁ h₂
    simp_all
  · have h₁ := congrArg (fun x : UInt8 => x.toBitVec.getLsbD 6) ha
    have h₂ := congrArg (fun x : UInt8 => x.toBitVec.getLsbD 6) hm
    simp at h₁ h₂
    simp_all
  · have h₁ := congrArg (fun x : UInt8 => x.toBitVec.getLsbD 6) ha
    have h₂ := congrArg (fun x : UInt8 => x.toBitVec.getLsbD 6) hm
    simp at h₁ h₂
    simp_all

theorem encoding_append (pre post : List Char) :
    encoding (pre ++ post) = encoding pre ++ encoding post := by
  simp [encoding, AsciiStrings100.bytes, List.flatMap_append, List.map_append]

theorem encoding_cons (c : Char) (cs : List Char) :
    encoding (c :: cs) = (String.utf8EncodeChar c).map byte ++ encoding cs := by
  simp [encoding, AsciiStrings100.bytes, List.map_append]

theorem prefix_boundary : PrefixBoundary := by
  intro pre post text ht
  change text.val = encoding (pre ++ post) at ht
  cases post with
  | nil => simp [AsciiHelpers101.boundary, ht]
  | cons c cs =>
    have hp : 0 < (String.utf8EncodeChar c).length := by
      simpa using c.utf8Size_pos
    cases he : String.utf8EncodeChar c with
    | nil => simp [he] at hp
    | cons b bs =>
      have hb : b.IsUTF8FirstByte := by
        have h := (UInt8.isUTF8FirstByte_getElem_utf8EncodeChar (hi := hp)).mpr rfl
        simpa [he] using h
      have hbb := first_byte_boundary b hb
      unfold AsciiHelpers101.boundary
      rw [ht, encoding_append]
      split
      · rfl
      · rw [List.getElem?_append_right (Nat.le_refl _)]
        simp [encoding_cons, he, hbb]

theorem mapped_head (xs : List UInt8) (b : UInt8) :
    (xs.map byte).head? = some (byte b) ↔ xs.head? = some b := by
  cases xs <;> simp

theorem minus_head (cs : List Char) :
    (encoding cs).head? = some (45#u8) ↔ cs.head? = some '-' := by
  change ((AsciiStrings100.bytes cs).map byte).head? = some (byte 45) ↔ _
  rw [mapped_head]
  cases cs with
  | nil => simp [AsciiStrings100.bytes]
  | cons c cs =>
    have hp : 0 < (String.utf8EncodeChar c).length := by
      simpa using c.utf8Size_pos
    cases he : String.utf8EncodeChar c with
    | nil => simp [he] at hp
    | cons b bs =>
      have hb : b = (45 : UInt8) ↔ c = '-' := by
        constructor
        · intro h
          apply (AsciiUtf8099.minus_scalar_exact c 0 hp _).1
          simpa [he] using h
        · intro h
          subst c
          have hm : String.utf8EncodeChar '-' = [(45 : UInt8)] := by decide
          have hh := congrArg List.head? (he.symm.trans hm)
          simpa using hh
      simp [AsciiStrings100.bytes, he, hb]

theorem unsigned : Unsigned := by
  intro cs text ht
  change text.val = encoding cs at ht
  by_cases hm : cs.head? = some '-'
  · obtain ⟨tail, hcs⟩ := List.head?_eq_some_iff.mp hm
    subst cs
    have hb : AsciiHelpers101.boundary text 1 = true := by
      have hlen : (encoding ['-']).length = 1 := by decide
      simpa only [hlen] using prefix_boundary ['-'] tail text ht
    refine ⟨text.drop (1#usize), ?_, ?_⟩
    · rw [AsciiHelpers102.unsigned_branch]
      simp [ht, (minus_head ('-' :: tail)).mpr (by simp), hb]
      all_goals exact rfl
    · change (text.drop (1#usize)).val = encoding (unsignedChars ('-' :: tail))
      simp [Slice.drop, Slice.from_val, ht, encoding_cons, unsignedChars]
      rfl
  · refine ⟨text, ?_, ?_⟩
    · rw [AsciiHelpers102.unsigned_branch]
      simp [ht, (minus_head cs).not.mpr hm]
      all_goals exact rfl
    · simpa [Represents, unsignedChars, hm] using ht

theorem idxOf_map_byte (xs : List UInt8) (b : UInt8) :
    (xs.map byte).idxOf (byte b) = xs.idxOf b := by
  induction xs with
  | nil => simp
  | cons a xs ih => simp [List.idxOf_cons, ih]

theorem encoded_dot_index (cs : List Char) :
    (encoding cs).idxOf (46#u8) = (AsciiStrings100.bytes cs).idxOf (46 : UInt8) := by
  exact idxOf_map_byte (AsciiStrings100.bytes cs) 46

theorem after_dot_boundary (cs : List Char) (text : Str) (ht : Represents text cs)
    (hk : cs.idxOf '.' < cs.length) :
    AsciiHelpers101.boundary text ((encoding cs).idxOf (46#u8) + 1) = true := by
  have hrep : Represents text (cs.take (cs.idxOf '.' + 1) ++ cs.drop (cs.idxOf '.' + 1)) := by
    simpa using ht
  have hb := prefix_boundary (cs.take (cs.idxOf '.' + 1)) (cs.drop (cs.idxOf '.' + 1)) text hrep
  have hl : (encoding (cs.take (cs.idxOf '.' + 1))).length =
      (encoding cs).idxOf (46#u8) + 1 := by
    rw [List.take_succ_eq_append_getElem hk, List.getElem_idxOf hk, encoding_append]
    rw [encoded_dot_index, AsciiStrings100.first_dot_index, List.length_append]
    have hlen : (encoding ['.']).length = 1 := by decide
    simp only [encoding, List.length_map] at hlen ⊢
    rw [hlen]
  simpa only [hl] using hb

theorem parts : Parts := by
  intro cs text ht
  change text.val = encoding cs at ht
  rw [AsciiHelpers102.parts_bytes]
  have hi := encoded_dot_index cs
  have hp := congrArg (List.map byte) (AsciiStrings100.first_dot_slices cs).1
  have hq := congrArg (List.map byte) (AsciiStrings100.first_dot_slices cs).2
  have hit : (encoding cs).idxOf (46#u8) < (encoding cs).length ↔ cs.idxOf '.' < cs.length := by
    rw [hi]
    simp only [encoding, List.length_map, List.idxOf_lt_length_iff, AsciiStrings100.dot_membership]
  by_cases hk : cs.idxOf '.' < cs.length
  · have hb := after_dot_boundary cs text ht hk
    simp only [ht, hit.mpr hk, ↓reduceIte, hb, partsChars, hk, Option.map_some]
    congr 2
    · rw [hi]
      simpa only [encoding, List.map_take] using hp
    · rw [hi]
      apply congrArg some
      simpa only [encoding, List.map_drop] using hq
  · simp [ht, hit.not.mpr hk, partsChars, hk]

end Utf8Helpers103Support
