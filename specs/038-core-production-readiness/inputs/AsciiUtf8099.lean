module
public import Init.Data.String.Basic
public import Init.Omega
public import Init.Data.UInt.Bitwise
public import Init.Data.BitVec.Lemmas
@[expose] public section
namespace AsciiUtf8099

private theorem scalar_size_one (c : Char)
    (hi : 0 < (String.utf8EncodeChar c).length)
    (hb : (String.utf8EncodeChar c)[0] = (45 : UInt8) ∨
          (String.utf8EncodeChar c)[0] = (46 : UInt8)) : c.utf8Size = 1 := by
  rcases c.utf8Size_eq with hs | hs | hs | hs
  · exact hs
  · simp only [String.utf8EncodeChar_eq_cons_cons hs, List.getElem_cons_zero] at hb
    rcases hb with hb | hb
    all_goals
      have h := congrArg (fun b : UInt8 => b.toBitVec.getLsbD 7) hb
      simp at h
  · simp only [String.utf8EncodeChar_eq_cons_cons_cons hs, List.getElem_cons_zero] at hb
    rcases hb with hb | hb
    all_goals
      have h := congrArg (fun b : UInt8 => b.toBitVec.getLsbD 7) hb
      simp at h
  · simp only [String.utf8EncodeChar_eq_cons_cons_cons_cons hs, List.getElem_cons_zero] at hb
    rcases hb with hb | hb
    all_goals
      have h := congrArg (fun b : UInt8 => b.toBitVec.getLsbD 7) hb
      simp at h

theorem delimiter_not_inside_scalar :
    ∀ (c : Char) (i : Nat) (hi : i < (String.utf8EncodeChar c).length),
      (String.utf8EncodeChar c)[i] = (45 : UInt8) ∨
      (String.utf8EncodeChar c)[i] = (46 : UInt8) → i = 0 := by
  intro c i hi hb
  apply (UInt8.isUTF8FirstByte_getElem_utf8EncodeChar (hi := hi)).mp
  rcases hb with hb | hb
  · rw [hb]
    decide
  · rw [hb]
    decide

theorem minus_scalar_exact :
    ∀ (c : Char) (i : Nat) (hi : i < (String.utf8EncodeChar c).length),
      (String.utf8EncodeChar c)[i] = (45 : UInt8) →
      c = '-' ∧ i = 0 ∧ c.utf8Size = 1 := by
  intro c i hi hb
  have hi0 := delimiter_not_inside_scalar c i hi (Or.inl hb)
  subst i
  have hs : c.utf8Size = 1 := scalar_size_one c hi (Or.inl hb)
  have hl : (String.utf8EncodeChar c).length = 1 := by simp [hs]
  have he : String.utf8EncodeChar c = [45] := by
    simpa [hb] using List.eq_getElem_of_length_eq_one (String.utf8EncodeChar c) hl
  have hc : c = '-' := String.utf8EncodeChar_inj (he.trans (by decide))
  exact ⟨hc, rfl, hs⟩

theorem dot_scalar_exact :
    ∀ (c : Char) (i : Nat) (hi : i < (String.utf8EncodeChar c).length),
      (String.utf8EncodeChar c)[i] = (46 : UInt8) →
      c = '.' ∧ i = 0 ∧ c.utf8Size = 1 := by
  intro c i hi hb
  have hi0 := delimiter_not_inside_scalar c i hi (Or.inr hb)
  subst i
  have hs : c.utf8Size = 1 := scalar_size_one c hi (Or.inr hb)
  have hl : (String.utf8EncodeChar c).length = 1 := by simp [hs]
  have he : String.utf8EncodeChar c = [46] := by
    simpa [hb] using List.eq_getElem_of_length_eq_one (String.utf8EncodeChar c) hl
  have hc : c = '.' := String.utf8EncodeChar_inj (he.trans (by decide))
  exact ⟨hc, rfl, hs⟩

end AsciiUtf8099

