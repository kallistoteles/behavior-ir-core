module
public import DecimalLegacy115
public import AsciiStrings100
@[expose] public section
open Aeneas Aeneas.Std Result

namespace DecimalScalar115
open DecimalLegacy115

abbrev byte (b : UInt8) : U8 := ⟨b.toBitVec⟩

def encoding (cs : List Char) : List U8 := (AsciiStrings100.bytes cs).map byte

private theorem byte_eq_iff (a b : UInt8) : byte a = byte b ↔ a = b := by
  constructor
  · intro h
    apply UInt8.toNat_inj.mp
    exact congrArg (fun (x : U8) => x.val) h
  · intro h
    rw [h]

private theorem encoding_cons (c : Char) (cs : List Char) :
    encoding (c :: cs) = (String.utf8EncodeChar c).map byte ++ encoding cs := by
  simp [encoding, AsciiStrings100.bytes, List.map_append]

private theorem encoding_append (left right : List Char) :
    encoding (left ++ right) = encoding left ++ encoding right := by
  simp [encoding, AsciiStrings100.bytes, List.flatMap_append, List.map_append]

private theorem encoding_empty (cs : List Char) : encoding cs = [] ↔ cs = [] := by
  cases cs with
  | nil => simp [encoding, AsciiStrings100.bytes]
  | cons c cs =>
    have hp : (String.utf8EncodeChar c).length > 0 := by simp [Char.utf8Size_pos]
    have hn : String.utf8EncodeChar c ≠ [] := by
      intro h
      simp [h] at hp
    simp [encoding_cons, hn]

private theorem split_idx (xs : List U8) :
    splitPoint xs =
      let k := xs.idxOf (46#u8)
      if k < xs.length then (xs.take k, some (xs.drop (k + 1))) else (xs, none) := by
  induction xs with
  | nil => simp [splitPoint]
  | cons x xs ih =>
    have hd : x.val = 46 ↔ x = 46#u8 := by scalar_tac
    by_cases h : x = 46#u8
    · simp [splitPoint, h]
    · rw [splitPoint, ite_eq_right (mt hd.mp h), ih]
      by_cases hk : xs.idxOf (46#u8) < xs.length <;>
        simp [h, hk, List.take_succ_cons, List.drop_succ_cons]

def unsignedChars (cs : List Char) : List Char :=
  if cs.head? = some '-' then cs.drop 1 else cs

def partsChars (cs : List Char) : List Char × Option (List Char) :=
  let k := cs.idxOf '.'
  if k < cs.length then (cs.take k, some (cs.drop (k + 1))) else (cs, none)

theorem unsigned_encoding (cs : List Char) :
    (encoding cs).drop (if (encoding cs).head?.any (fun b => b.val == 45) then 1 else 0) =
      encoding (unsignedChars cs) := by
  have he := congrArg (List.map byte) (AsciiStrings100.unsigned_exact cs)
  unfold encoding unsignedChars
  cases h : (AsciiStrings100.bytes cs).head? with
  | none => simpa [List.head?_map, h] using he
  | some b =>
    have hb : (byte b).val = b.toNat := rfl
    have hm : b.toNat = 45 ↔ b = (45 : UInt8) := by
      change b.toNat = (45 : UInt8).toNat ↔ _
      exact UInt8.toNat_inj
    have h45 : (byte (45 : UInt8)).val = 45 := rfl
    by_cases hb' : b = (45 : UInt8)
    · simpa [List.head?_map, h, h45, hb', List.map_drop] using he
    · simpa [List.head?_map, h, hb, hm, hb', List.map_drop] using he

theorem split_encoding (cs : List Char) :
    splitPoint (encoding cs) =
      (encoding (partsChars cs).1, (partsChars cs).2.map encoding) := by
  have hi {xs : List UInt8} : (xs.map byte).idxOf (byte 46) = xs.idxOf (46 : UInt8) := by
    induction xs with
    | nil => simp
    | cons x xs ih => simp only [List.map_cons, List.idxOf_cons, beq_iff_eq, byte_eq_iff, ih]
  have hi' : (encoding cs).idxOf (46#u8) = (AsciiStrings100.bytes cs).idxOf (46 : UInt8) := hi
  have hm : (encoding cs).idxOf (46#u8) < (encoding cs).length ↔ cs.idxOf '.' < cs.length := by
    rw [hi']
    simp only [encoding, List.length_map, List.idxOf_lt_length_iff, AsciiStrings100.dot_membership]
  rw [split_idx]
  dsimp only
  by_cases hk : cs.idxOf '.' < cs.length
  · rw [ite_eq_left (hm.mpr hk), partsChars, ite_eq_left hk, hi']
    dsimp only [encoding, Option.map_some]
    have h := AsciiStrings100.first_dot_slices cs
    rw [← List.map_take, ← List.map_drop, h.1, h.2]
  · simp [partsChars, hk, mt hm.mp hk]

def CharDigit (c : Char) : Prop := 48 ≤ c.toNat ∧ c.toNat ≤ 57

def CharDigits (cs : List Char) : Prop := ∀ c ∈ cs, CharDigit c

private theorem first_lt128_is_ascii (c : Char)
    (h : ((String.utf8EncodeChar c)[0]'(by simp [Char.utf8Size_pos])).toNat < 128) :
    c.utf8Size = 1 := by
  have hh := Nat.testBit_lt_two_pow (i := 7) h
  rcases c.utf8Size_eq with he | he | he | he
  · exact he
  · simp only [String.utf8EncodeChar_eq_cons_cons he, List.getElem_cons_zero,
        UInt8.toNat_or, Nat.testBit_or,
        show ((192 : UInt8).toNat).testBit 7 = true by decide] at hh
    simp at hh
  · simp only [String.utf8EncodeChar_eq_cons_cons_cons he, List.getElem_cons_zero,
        UInt8.toNat_or, Nat.testBit_or,
        show ((224 : UInt8).toNat).testBit 7 = true by decide] at hh
    simp at hh
  · simp only [String.utf8EncodeChar_eq_cons_cons_cons_cons he, List.getElem_cons_zero,
        UInt8.toNat_or, Nat.testBit_or,
        show ((240 : UInt8).toNat).testBit 7 = true by decide] at hh
    simp at hh

private theorem char_digit_ascii (c : Char) (h : CharDigit c) : c.utf8Size = 1 := by
  apply Char.utf8Size_eq_one_iff.mpr
  change c.toNat ≤ 127
  exact le_trans h.2 (by decide)

private theorem ascii_value (c : Char) (h : c.utf8Size = 1) :
    (byte c.val.toUInt8).val = c.toNat := by
  have hc : c.toNat ≤ 127 := Char.utf8Size_eq_one_iff.mp h
  change c.val.toUInt8.toNat = c.toNat
  rw [UInt32.toNat_toUInt8]
  change c.toNat ≤ 127 at hc
  change c.toNat % 2^8 = c.toNat
  exact Nat.mod_eq_of_lt (by omega)

private theorem encoding_digit_scalar (c : Char) :
    Digits ((String.utf8EncodeChar c).map byte) ↔ CharDigit c := by
  constructor
  · intro h
    have hp : 0 < (String.utf8EncodeChar c).length := by simp [Char.utf8Size_pos]
    let b := (String.utf8EncodeChar c)[0]'hp
    have hb : IsDigit (byte b) := h _ (List.mem_map.mpr ⟨b, List.getElem_mem hp, rfl⟩)
    have hlow : b.toNat < 128 := by
      have hh : b.toNat ≤ 57 := hb.2
      omega
    have hsize := first_lt128_is_ascii c hlow
    have hv : b = c.val.toUInt8 := by
      simp [b, String.utf8EncodeChar_eq_singleton hsize]
    rw [hv] at hb
    simpa only [IsDigit, ascii_value c hsize, CharDigit] using hb
  · intro h
    have hp := char_digit_ascii c h
    intro b hb
    simp only [String.utf8EncodeChar_eq_singleton hp, List.map_cons, List.map_nil,
      List.mem_singleton] at hb
    subst b
    simpa only [IsDigit, ascii_value c hp, CharDigit] using h

theorem digits_encoding (cs : List Char) : Digits (encoding cs) ↔ CharDigits cs := by
  induction cs with
  | nil => simp [Digits, encoding, AsciiStrings100.bytes, CharDigits]
  | cons c cs ih =>
    rw [encoding_cons]
    have h : Digits ((String.utf8EncodeChar c).map byte ++ encoding cs) ↔
        Digits ((String.utf8EncodeChar c).map byte) ∧ Digits (encoding cs) := by
      simp only [Digits, List.mem_append, or_imp, forall_and]
    rw [h, encoding_digit_scalar, ih]
    simp [CharDigits]

theorem length_encoding_digits (cs : List Char) (hd : CharDigits cs) :
    (encoding cs).length = cs.length := by
  induction cs with
  | nil => rfl
  | cons c cs ih =>
    have hd' : CharDigits cs := fun x hx => hd x (List.mem_cons_of_mem _ hx)
    have hp := char_digit_ascii c (hd c (by simp))
    simp [encoding_cons, hp, ih hd']
    omega

theorem trimmed_length_encoding_digits (cs : List Char) (hd : CharDigits cs) :
    ((encoding cs).dropWhile isZero).length =
      (cs.dropWhile (fun c => c.toNat == 48)).length := by
  induction cs with
  | nil => rfl
  | cons c cs ih =>
    have hd' : CharDigits cs := fun x hx => hd x (List.mem_cons_of_mem _ hx)
    have hp := char_digit_ascii c (hd c (by simp))
    have hb : isZero (byte c.val.toUInt8) = (c.toNat == 48) := by
      rw [isZero, ascii_value c hp]
    simp only [encoding_cons, String.utf8EncodeChar_eq_singleton hp, List.map_cons,
      List.map_nil, List.singleton_append, List.dropWhile_cons, hb]
    by_cases hz : c.toNat = 48
    · simp [hz, ih hd']
    · simp [hz, length_encoding_digits cs hd']

def CharGroup (cs : List Char) : Prop := cs ≠ [] ∧ CharDigits cs

def CharTail : Option (List Char) → Prop
  | none => True
  | some cs => CharGroup cs

def charGate (cs : List Char) : Prop :=
  let (whole, fraction) := partsChars (unsignedChars cs)
  CharGroup whole ∧ CharTail fraction ∧
    ((whole ++ fraction.getD []).dropWhile (fun c => c.toNat == 48)).length ≤ 28 ∧
    (fraction.getD []).length ≤ 28

private theorem group_encoding (cs : List Char) : Group false (encoding cs) ↔ CharGroup cs := by
  simp [DecimalLegacy115.Group, CharGroup, encoding_empty, digits_encoding]

theorem gate_encoding (cs : List Char) :
    legacyGate (encoding cs) ↔ charGate cs := by
  rw [legacyGate, unsigned_encoding]
  unfold legacyBody charGate
  rw [split_encoding]
  cases h : partsChars (unsignedChars cs) with
  | mk whole fraction =>
    cases fraction with
    | none =>
      simp only [Option.map_none, Option.getD_none, List.append_nil, List.length_nil, tailSyntax,
        CharTail, true_and, and_true, Nat.zero_le, group_encoding]
      constructor
      · intro ⟨hg, hw⟩
        exact ⟨hg, (trimmed_length_encoding_digits whole hg.2) ▸ hw⟩
      · intro ⟨hg, hw⟩
        exact ⟨hg, (trimmed_length_encoding_digits whole hg.2).symm ▸ hw⟩
    | some frac =>
      simp only [Option.map_some, Option.getD_some, tailSyntax, CharTail, group_encoding]
      constructor
      · intro ⟨hg, hh, hw, hf⟩
        have hd : CharDigits (whole ++ frac) := by
          intro c hc
          rcases List.mem_append.mp hc with hm | hm
          · exact hg.2 c hm
          · exact hh.2 c hm
        rw [← encoding_append, trimmed_length_encoding_digits _ hd] at hw
        rw [length_encoding_digits _ hh.2] at hf
        exact ⟨hg, hh, hw, hf⟩
      · intro ⟨hg, hh, hw, hf⟩
        have hd : CharDigits (whole ++ frac) := by
          intro c hc
          rcases List.mem_append.mp hc with hm | hm
          · exact hg.2 c hm
          · exact hh.2 c hm
        rw [← encoding_append, trimmed_length_encoding_digits _ hd, length_encoding_digits _ hh.2]
        exact ⟨hg, hh, hw, hf⟩

theorem generated_text_scalar (text : Str) (cs : List Char) (h : text.val = encoding cs) :
    decimal_text_gate.accepts_decimal_text text = ok true ↔ charGate cs := by
  rw [generated_text_legacy, h, gate_encoding]

end DecimalScalar115
